select
    order_item_id::text as order_item_id,
    order_id::text as order_id,
    product_id::text as product_id,
    cost_id::text as cost_id,
    promotion_id::text as promotion_id,
    quantity::bigint as quantity,
    unit_price_cents::bigint as unit_price_cents,
    unit_discount_cents::bigint as unit_discount_cents,
    _load_id as source_load_id,
    _source_row as source_row
from {{ source('e1', 'order_items') }}
