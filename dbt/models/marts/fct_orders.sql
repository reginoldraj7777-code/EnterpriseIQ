-- Grain: one completed order. Shipping/tax retained separately from merchandise.
with sales as (
    select order_id, sum(net_revenue_cents) as net_revenue_cents,
           sum(gross_profit_cents) as gross_profit_cents
    from {{ ref('fct_sales') }} group by order_id
), captures as (
    select order_id, sum(amount_cents) as captured_cents
    from {{ ref('stg_payments') }} group by order_id
)
select o.order_id, o.customer_id, o.region_id, o.channel_id, o.ordered_on,
       o.currency, o.tax_cents, o.shipping_cents, o.source_load_id,
       s.net_revenue_cents, s.gross_profit_cents, c.captured_cents
from {{ ref('stg_orders') }} o
join sales s on s.order_id = o.order_id
left join captures c on c.order_id = o.order_id
where o.status = 'completed'
