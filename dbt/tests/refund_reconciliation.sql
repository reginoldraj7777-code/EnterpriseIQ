with returned as (
 select order_item_id, sum(quantity) as returned_quantity
 from {{ ref('stg_returns') }} group by order_item_id
)
select r.return_id
from {{ ref('stg_returns') }} r
join {{ ref('stg_order_items') }} i on i.order_item_id = r.order_item_id
join {{ ref('stg_orders') }} o on o.order_id = i.order_id
join {{ source('e1', 'ingestion_runs') }} m on m.load_id = r.source_load_id
join returned t on t.order_item_id = i.order_item_id
where r.refund_cents <> r.quantity::numeric * (i.unit_price_cents - i.unit_discount_cents)
 or r.refund_tax_cents <> r.quantity::numeric * floor(((i.unit_price_cents - i.unit_discount_cents)::numeric * (m.config->>'tax_bps')::numeric + 5000)/10000)
 or t.returned_quantity > i.quantity or o.status <> 'completed'
 or r.returned_on < o.ordered_on or r.refunded_on < r.returned_on
 or r.refunded_on > (m.config->>'as_of_date')::date
