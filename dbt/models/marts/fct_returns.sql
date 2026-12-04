-- Grain: one refunded return event. Preserve event dates and original-order cohort.
select r.*, i.order_id, i.product_id, i.promotion_id,
       o.customer_id, o.region_id, o.channel_id,
       to_char(o.ordered_on, 'YYYY-MM') as order_cohort
from {{ ref('stg_returns') }} r
join {{ ref('stg_order_items') }} i on i.order_item_id = r.order_item_id
join {{ ref('stg_orders') }} o on o.order_id = i.order_id
