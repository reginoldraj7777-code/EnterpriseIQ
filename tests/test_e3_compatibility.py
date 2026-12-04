import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from scripts.powerbi_model_checks import inspect_model_definitions, validate_projection, validate_table_names

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('name', ['Measures', 'measures', 'MEASURES', 'mEaSuReS'])
def test_reserved_measures_table_is_rejected_case_insensitively(name):
    with pytest.raises(ValueError, match='Reserved semantic model table name'):
        validate_table_names(['Sales', name])


def test_underscore_measures_table_is_allowed():
    validate_table_names(['Sales', '_Measures', 'Date'])


def test_duplicate_table_names_are_rejected_case_insensitively():
    with pytest.raises(ValueError, match='Duplicate semantic model table name'):
        validate_table_names(['Sales', 'sales'])


def test_real_model_has_nonreserved_measure_table_and_58_unique_measures():
    root = Path(__file__).resolve().parents[1]
    model = inspect_model_definitions(root/'powerbi/EnterpriseIQ.SemanticModel/definition')
    assert '_Measures' in model['tables']
    assert model['measure_count'] == len(model['tables']['_Measures']['measures']) == 58


@pytest.mark.parametrize(('declaration', 'property_name'), [
    ('customer_id', 'customer_id'),
    ("'Sales region'", 'Sales region'),
    ("'Buyer''s name'", "Buyer's name"),
])
def test_desktop_column_declarations_resolve_visual_bindings(tmp_path, declaration, property_name):
    (tmp_path/'tables').mkdir()
    (tmp_path/'model.tmdl').write_text('model Model\nref table Customers\n', encoding='utf-8-sig')
    (tmp_path/'tables/Customers.tmdl').write_text(
        f'table Customers\n\tcolumn {declaration}\n\t\tdataType: string\n', encoding='utf-8-sig')
    tables = inspect_model_definitions(tmp_path)['tables']
    binding = {'Expression': {'SourceRef': {'Entity': 'Customers'}}, 'Property': property_name}
    validate_projection({'field': {'Column': binding}}, tables)
    with pytest.raises(ValueError, match='Unknown Measure'):
        validate_projection({'field': {'Measure': binding}}, tables)
    with pytest.raises(ValueError, match='Unknown Column'):
        validate_projection({'field': {'Column': {**binding, 'Property': 'missing'}}}, tables)


def test_generator_preserves_manual_save_and_prior_preview(tmp_path):
    project = tmp_path/'powerbi'
    shutil.copytree(ROOT/'powerbi', project, ignore=shutil.ignore_patterns('.pbi'))
    scripts = tmp_path/'scripts'
    scripts.mkdir()
    for name in ('build_e3_powerbi.py', 'powerbi_model_checks.py'):
        shutil.copyfile(ROOT/'scripts'/name, scripts/name)
    exports = tmp_path/'artifacts/e2/exports'
    exports.mkdir(parents=True)
    # Preview generation uses only the schema headers of the six exports.
    for table in ('fct_sales', 'dim_customers', 'dim_products', 'dim_regions', 'dim_channels', 'dim_promotions'):
        (exports/f'SYNTHETIC_{table}.csv').write_text('source_row\n')
    model = Path('EnterpriseIQ.SemanticModel/definition/model.tmdl')
    with (project/model).open('a', encoding='utf-8') as handle:
        handle.write('\nannotation ManualMetadata = keep-me\n')
    visual = next(project.glob('*.Report/definition/pages/*/visuals/e3_slicer_1/visual.json'))
    data = json.loads(visual.read_bytes())
    data['position']['x'] = 371
    visual.write_text(json.dumps(data), encoding='utf-8')
    before = {p.relative_to(project): p.read_bytes() for p in project.rglob('*') if p.is_file()}

    def generate_preview():
        result = subprocess.run([sys.executable, str(scripts/'build_e3_powerbi.py')],
                                capture_output=True, check=True, text=True)
        return Path(json.loads(result.stdout)['preview'])

    first = generate_preview()
    second = generate_preview()
    assert first != second and first.is_relative_to(tmp_path/'artifacts/e3/previews')
    assert (first/model).read_bytes() == (second/model).read_bytes() == before[model]
    assert json.loads((second/'measure_catalog.json').read_bytes()) == json.loads(before[Path('measure_catalog.json')])
    assert {p.relative_to(project): p.read_bytes() for p in project.rglob('*') if p.is_file()} == before


def test_customer_cohort_and_zero_repeat_acceptance_inputs(source):
    _, tables = source
    completed = [order for order in tables['orders'] if order['status'] == 'completed']
    customer = [order for order in completed if order['customer_id'] == 'C004']
    assert max(order['ordered_on'] for order in completed)[:7] == '2026-02'
    assert len(customer) == 1 and customer[0]['ordered_on'].startswith('2026-01')
    lines = [row for row in tables['order_items'] if row['order_id'] == customer[0]['order_id']]
    refunds = sum(r['refund_cents'] for r in tables['returns']
                  if r['order_item_id'] in {line['order_item_id'] for line in lines})
    assert sum(r['quantity']*(r['unit_price_cents']-r['unit_discount_cents']) for r in lines) - refunds == 53500
    east = next(r['region_id'] for r in tables['regions'] if r['region_name'] == 'East')
    store = next(c['channel_id'] for c in tables['channels'] if c['channel_name'] == 'Store')
    customers = [r['customer_id'] for r in completed if r['ordered_on'].startswith('2026-01')
                 and r['region_id'] == east and r['channel_id'] == store]
    assert len(set(customers)) == len(customers) == 7
    assert not any(r['ordered_on'].startswith('2026-03') for r in completed)


def test_authored_cohort_and_repeat_dax_contract():
    # Structural regression; the matching result assertions run in Desktop query view.
    catalog = json.loads((ROOT/'powerbi/measure_catalog.json').read_bytes())
    model = (ROOT/'powerbi/EnterpriseIQ.SemanticModel/definition/tables/_Measures.tmdl').read_text(encoding='utf-8-sig')
    anchor = catalog['Current Period']['dax']
    rate = catalog['Repeat Purchase Rate']['dax']
    assert anchor in model and rate in model
    compact = ''.join(anchor.split())
    assert 'CALCULATE(MAX(Sales[ordered_on]),' in compact
    for dimension in ("'Date'", 'Customers', 'Regions', 'Channels', 'Products', 'Promotions'):
        assert f'ALLSELECTED({dimension})' in compact
    assert 'IF(NOTISBLANK(latestOrder),DATE(YEAR(latestOrder),MONTH(latestOrder),1))' in compact
    assert ''.join(rate.split()) == (
        'DIVIDE(COALESCE(COUNTROWS(FILTER(VALUES(Customers[customer_id]),'
        'CALCULATE([CompletedOrders])>=2)),0),[ActiveCustomers])')
