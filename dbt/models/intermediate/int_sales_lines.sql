-- Grain: one completed order line. All joins are many-to-one.
select i.order_item_id, i.order_id, i.product_id, i.cost_id, i.promotion_id,
       o.customer_id, o.region_id, o.channel_id, o.ordered_on,
       to_char(o.ordered_on, 'YYYY-MM') as period,
       o.currency, i.source_load_id,
       i.quantity as sold_quantity,
       coalesce(r.returned_quantity, 0) as returned_quantity,
       coalesce(r.restocked_quantity, 0) as restocked_quantity,
       i.unit_price_cents, i.unit_discount_cents, c.unit_cost_cents,
       i.quantity::numeric * i.unit_price_cents as gross_sales_cents,
       i.quantity::numeric * i.unit_discount_cents as discounts_cents,
       coalesce(r.refunds_cents, 0) as refunds_cents,
       (i.quantity::numeric - coalesce(r.restocked_quantity, 0)) * c.unit_cost_cents as cogs_cents
from {{ ref('stg_order_items') }} i
join {{ ref('stg_orders') }} o on o.order_id = i.order_id
join {{ ref('stg_product_costs') }} c on c.cost_id = i.cost_id
left join {{ ref('int_returns_by_line') }} r on r.order_item_id = i.order_item_id
where o.status = 'completed'
