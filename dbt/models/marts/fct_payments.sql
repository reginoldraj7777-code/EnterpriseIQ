-- Grain: one settled capture; separate fact to prevent revenue fanout.
select p.*, o.customer_id, o.region_id, o.channel_id
from {{ ref('stg_payments') }} p
join {{ ref('stg_orders') }} o on o.order_id = p.order_id
