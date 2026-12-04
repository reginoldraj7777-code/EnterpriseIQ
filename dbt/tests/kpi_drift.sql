-- Independent raw aggregation, including a correlated return adjustment per line.
with raw_lines as (
 select to_char(o.ordered_on,'YYYY-MM') as period,
        i.quantity::numeric * i.unit_price_cents as gross,
        i.quantity::numeric * i.unit_discount_cents as discount,
        coalesce((select sum(r.refund_cents) from {{ source('e1','returns') }} r where r.order_item_id=i.order_item_id),0) as refund,
        (i.quantity::numeric - coalesce((select sum(r.quantity) from {{ source('e1','returns') }} r where r.order_item_id=i.order_item_id and r.restocked=1),0)) * c.unit_cost_cents as cost
 from {{ source('e1','order_items') }} i
 join {{ source('e1','orders') }} o using(order_id)
 join {{ source('e1','product_costs') }} c using(cost_id)
 where o.status='completed'
), expected as (
 select period,sum(gross) as gross,sum(gross-discount-refund) as revenue,sum(cost) as cost,
        sum(gross-discount-refund-cost) as profit from raw_lines group by period
)
select coalesce(e.period,m.period) as period from expected e
full join {{ ref('monthly_commercial_performance') }} m using(period)
where e.period is null or m.period is null or e.gross <> m.gross_sales_cents
 or e.revenue <> m.net_revenue_cents or e.cost <> m.cogs_cents or e.profit <> m.gross_profit_cents
 or round(100.0*e.profit/nullif(e.revenue,0),6) is distinct from m.gross_margin_pct
