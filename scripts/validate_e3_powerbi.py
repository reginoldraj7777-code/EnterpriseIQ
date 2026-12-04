"""Validate authored PBIR using official schemas and check all visual field bindings."""

import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

import jsonschema
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7
import requests
from powerbi_model_checks import inspect_model_definitions, validate_projection

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'artifacts/e3/schemas'
BASE = 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/'


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--download-schemas', action='store_true')
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    known = {'visualContainer/2.5.0/schema.json':'visualContainer.json', 'page/2.1.0/schema.json':'page.json',
             'report/3.3.0/schema.json':'report.json', 'pagesMetadata/1.1.0/schema.json':'pagesMetadata.json'}
    retrieved = {}

    def retrieve(uri: str):
        if urlsplit(uri).hostname != 'developer.microsoft.com' or not uri.startswith(BASE):
            raise ValueError('Unexpected schema source: ' + uri)
        relative = uri.removeprefix(BASE)
        path = CACHE / known.get(relative, hashlib.sha256(uri.encode()).hexdigest()+'.json')
        if not path.exists():
            if not args.download_schemas:
                raise ValueError('Missing cached schema; rerun with --download-schemas: '+uri)
            response = requests.get(uri, timeout=30)
            response.raise_for_status()
            path.write_text(json.dumps(response.json(), indent=2), encoding='utf-8')
        schema = json.loads(path.read_text(encoding='utf-8'))
        schema.setdefault('$id', uri)
        retrieved[uri] = hashlib.sha256(path.read_bytes()).hexdigest()
        return Resource.from_contents(schema, default_specification=DRAFT7)

    registry = Registry(retrieve=retrieve)
    model = json.loads((ROOT/'reports/e3/tmdl_validation.json').read_text(encoding='utf-8-sig'))
    catalog = json.loads((ROOT/'powerbi/measure_catalog.json').read_text(encoding='utf-8-sig'))
    definitions = ROOT/'powerbi/EnterpriseIQ.SemanticModel/definition/tables'
    name_checks = inspect_model_definitions(definitions.parent)
    assert set(model['tables']) == set(name_checks['tables']), 'Native TOM results are stale; rerun validate_e3_tmdl.ps1'
    actual_hashes = {p.relative_to(definitions.parent).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in definitions.parent.rglob('*.tmdl')}
    assert actual_hashes == model['model_file_sha256'], 'Rerun the native TMDL check on this save'
    tables = name_checks['tables']
    columns = {name: table['columns'] for name, table in tables.items()}
    assert set(catalog) == set(model['measure_definitions']) == set(tables['_Measures']['measures'])
    assert len(catalog) == name_checks['measure_count'] == 58
    dependencies = {}
    for measure_name, definition in catalog.items():
        native = model['measure_definitions'][measure_name]
        assert native['dax'].strip().splitlines() == definition['dax'].strip().splitlines(), measure_name
        assert (native['format'], native['folder']) == (definition['format'], definition['folder']), measure_name
        dependencies[measure_name] = []
        for match in re.finditer(r"(?:(?:'([^']+)'|\b([A-Za-z_]\w*))\s*)?\[([^\]]+)\]", definition['dax']):
            table, simple_table, name = match.groups()
            if table or simple_table:
                assert name in columns.get(table or simple_table, set()), (measure_name, table or simple_table, name)
            else:
                assert name in catalog, (measure_name,name)
                dependencies[measure_name].append(name)
    def visit(name, active, done):
        assert name not in active, 'Cyclic measure dependency: '+name
        if name in done:return
        for dep in dependencies[name]:visit(dep,active|{name},done)
        done.add(name)
    done=set()
    for name in dependencies:visit(name,set(),done)
    report = ROOT/'powerbi/EnterpriseIQ.Report/definition'
    checked, errors = [], []
    projection_count = 0
    for path in sorted(report.rglob('*.json')):
        data = json.loads(path.read_text(encoding='utf-8-sig'))
        if '$schema' not in data:
            raise ValueError('Missing schema declaration: '+str(path))
        resource = retrieve(data['$schema'])
        schema = resource.contents
        validator = jsonschema.validators.validator_for(schema)(schema, registry=registry)
        for error in validator.iter_errors(data):
            errors.append({'file':path.relative_to(ROOT).as_posix(), 'path':list(error.absolute_path), 'message':error.message})
        checked.append(path.relative_to(ROOT).as_posix())
        if path.name == 'visual.json':
            visual = data['visual']
            for role, state in visual.get('query',{}).get('queryState',{}).items():
                for projection in state['projections']:
                    validate_projection(projection, tables)
                    projection_count += 1
    pages = json.loads((report/'pages/pages.json').read_text(encoding='utf-8-sig'))
    project = json.loads((ROOT/'powerbi/EnterpriseIQ.pbip').read_text(encoding='utf-8-sig'))
    assert (ROOT/'powerbi'/project['artifacts'][0]['report']['path']).resolve() == report.parent.resolve()
    connection = json.loads((report.parent/'definition.pbir').read_text(encoding='utf-8-sig'))
    assert (report.parent/connection['datasetReference']['byPath']['path']).resolve() == definitions.parent.parent.resolve()
    assert len(pages['pageOrder']) == len(set(pages['pageOrder'])) == 3
    assert pages['activePageName'] in pages['pageOrder']
    visual_count = 0
    for page_id in pages['pageOrder']:
        page = json.loads((report/'pages'/page_id/'page.json').read_text(encoding='utf-8-sig'))
        tab_orders = []
        for path in (report/'pages'/page_id/'visuals').glob('*/visual.json'):
            visual_count += 1
            p = json.loads(path.read_text(encoding='utf-8-sig'))['position']
            tab_orders.append(p['tabOrder'])
            assert p['x'] >= 0 and p['y'] >= 0 and p['x']+p['width'] <= page['width'] and p['y']+p['height'] <= page['height'], path
        assert len(tab_orders) == len(set(tab_orders)), page_id
    assert model['status']=='PASS' and len(model['relationships'])==6
    assert all(r['active'] and r['from_cardinality']=='Many' and r['to_cardinality']=='One' and r['filter']=='OneDirection' for r in model['relationships'])
    assert {(r['from'], r['to']) for r in model['relationships']} == {
        ('Sales.customer_id','Customers.customer_id'), ('Sales.channel_id','Channels.channel_id'),
        ('Sales.ordered_on','Date.Date'), ('Sales.product_id','Products.product_id'),
        ('Sales.region_id','Regions.region_id'), ('Sales.promotion_id','Promotions.promotion_id')}
    theme_schema_path = CACHE/'theme.json'
    if not theme_schema_path.is_file():
        if not args.download_schemas:
            raise ValueError('Missing official reportThemeSchema-2.156.json cache; rerun with --download-schemas')
        response = requests.get('https://raw.githubusercontent.com/microsoft/powerbi-desktop-samples/main/Report%20Theme%20JSON%20Schema/reportThemeSchema-2.156.json', timeout=30)
        response.raise_for_status()
        theme_schema_path.write_text(json.dumps(response.json(),indent=2),encoding='utf-8')
    theme_path = report.parent/'StaticResources/RegisteredResources/EnterpriseIQTheme.json'
    theme_schema = json.loads(theme_schema_path.read_text(encoding='utf-8-sig'))
    for error in jsonschema.Draft7Validator(theme_schema).iter_errors(json.loads(theme_path.read_text(encoding='utf-8-sig'))):
        errors.append({'file':theme_path.relative_to(ROOT).as_posix(),'path':list(error.absolute_path),'message':error.message})
    result = {'status':'FAIL' if errors else 'PASS','checked_files':checked,'visual_count':visual_count,'theme_validated':True,
              'measure_count':len(catalog),'projection_count':projection_count,'model_name_checks':name_checks,'measure_dependencies':dependencies,'schema_sha256':retrieved,
              'theme_schema_sha256':hashlib.sha256(theme_schema_path.read_bytes()).hexdigest(),'errors':errors,
              'limits':'File/schema/metadata and field-reference checks only; no Desktop opening, refresh, DAX execution, rendering or interaction was performed.'}
    destination = ROOT/'reports/e3/pbir_validation.json'
    destination.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'files':len(checked),'visuals':visual_count,'errors':errors[:12]},indent=2))
    if errors:
        raise SystemExit(1)


if __name__=='__main__':
    main()
