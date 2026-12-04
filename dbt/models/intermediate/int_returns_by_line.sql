-- Grain: one returned order_item_id; aggregate before joining to sales.
select order_item_id,
       sum(quantity) as returned_quantity,
       sum(case when restocked = 1 then quantity else 0 end) as restocked_quantity,
       sum(refund_cents) as refunds_cents
from {{ ref('stg_returns') }}
group by order_item_id
