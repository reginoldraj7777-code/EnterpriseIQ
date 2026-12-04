"""Read-only source-side E3 checks. This does not execute or simulate DAX."""

from collections import defaultdict
import csv
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone
import json
from pathlib import Path

from enterpriseiq.postgres import connect

ROOT = Path(__file__).resolve().parents[1]
EXPORTS = ROOT/'artifacts/e2/exports'


def read(table):
    with (EXPORTS/f'SYNTHETIC_{table}.csv').open(encoding='utf-8',newline='') as handle:
        return list(csv.DictReader(handle))


def main():
    sales = read('fct_sales')
    assert len({r['order_item_id'] for r in sales}) == len(sales)
    counts = {}
    with connect() as db:
        for table in ['fct_sales','dim_customers','dim_products','dim_regions','dim_channels','dim_promotions']:
            exported = read(table)
            cursor = db.execute(f'SELECT * FROM e2_marts.{table}')
            names = [c.name for c in cursor.description]
            actual = [{k:'' if v is None else str(v) for k,v in zip(names,row)} for row in cursor]
            canonical = lambda rows: sorted(json.dumps(r,sort_keys=True) for r in rows)
            assert canonical(actual)==canonical(exported), table+' export/actual PostgreSQL mismatch'
            counts[table] = len(actual)
    for table,key in [('dim_customers','customer_id'),('dim_products','product_id'),('dim_regions','region_id'),('dim_channels','channel_id'),('dim_promotions','promotion_id')]:
        keys=[r[key] for r in read(table)]
        assert len(keys)==len(set(keys)) and all(keys)
        assert all(not r[key] or r[key] in keys for r in sales)
    measures=['gross_sales_cents','discounts_cents','refunds_cents','net_revenue_cents','cogs_cents','gross_profit_cents']
    periods={}
    group_rows=[]
    for period in sorted({r['period'] for r in sales}):
        rows=[r for r in sales if r['period']==period]
        values={k:sum(int(r[k]) for r in rows) for k in measures}
        assert values['net_revenue_cents']==values['gross_sales_cents']-values['discounts_cents']-values['refunds_cents']
        assert values['gross_profit_cents']==values['net_revenue_cents']-values['cogs_cents']
        values['gross_margin_pct']=str((Decimal(values['gross_profit_cents'])*100/values['net_revenue_cents']).quantize(Decimal('0.000001'),rounding=ROUND_HALF_UP)) if values['net_revenue_cents'] else None
        values['completed_orders']=len({r['order_id'] for r in rows})
        values['active_customers']=len({r['customer_id'] for r in rows})
        customer_orders=defaultdict(set)
        for r in rows:customer_orders[r['customer_id']].add(r['order_id'])
        values['repeat_customers']=sum(len(ids)>=2 for ids in customer_orders.values())
        values['units_sold']=sum(int(r['sold_quantity']) for r in rows)
        values['returned_units']=sum(int(r['returned_quantity']) for r in rows)
        # Disjoint dimension groups must roll up exactly, without joining facts together.
        for key in ['region_id','channel_id','product_id','customer_id','promotion_id']:
            grouped=defaultdict(int)
            for r in rows:grouped[r[key]]+=int(r['net_revenue_cents'])
            assert sum(grouped.values())==values['net_revenue_cents']
            for member,net in sorted(grouped.items()):
                subset=[r for r in rows if r[key]==member]
                group_rows.append({'period':period,'dimension':key,'member':member or '(no promotion)',
                                   'net_revenue_cents':net,'gross_profit_cents':sum(int(r['gross_profit_cents']) for r in subset),
                                   'completed_orders':len({r['order_id'] for r in subset})})
        periods[period]=values
    reference=json.loads((ROOT/'reports/e2/reconciliation.json').read_text())['layers']['dbt_mart']
    for row in reference:
        assert all(periods[row['period']][key]==value for key,value in row.items() if key!='period')
    ordered=list(periods.values())
    previous,current=ordered[-2:]
    bridge=[previous['gross_profit_cents'],current['gross_sales_cents']-previous['gross_sales_cents'],
            -(current['discounts_cents']-previous['discounts_cents']),-(current['refunds_cents']-previous['refunds_cents']),
            -(current['cogs_cents']-previous['cogs_cents'])]
    assert sum(bridge)==current['gross_profit_cents']
    report={'status':'PASS','synthetic':True,'executed_at_utc':datetime.now(timezone.utc).isoformat(),'scope':'Actual PostgreSQL vs verified E2 exports and independent source-side arithmetic; Power BI/DAX execution remains UNVERIFIED',
            'row_counts':counts,'periods':periods,'bridge_cents':bridge,'ending_profit_cents':sum(bridge),
            'checks':['unique sales line grain','six exports equal actual PostgreSQL','dimension key uniqueness and fact relationships','five core KPIs equal E2','discount/refund/cost arithmetic','dimension rollups','profit bridge reconciles'],
            'power_bi_measure_reconciliation':'UNVERIFIED — execute supplied DAX queries manually after Desktop refresh'}
    out=ROOT/'reports/e3/source_reconciliation.json';out.parent.mkdir(exist_ok=True,parents=True)
    out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    with (out.parent/'expected_dimension_totals.csv').open('w',newline='',encoding='utf-8') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(group_rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(group_rows)
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
