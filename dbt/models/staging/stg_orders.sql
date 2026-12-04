select
    order_id::text as order_id,
    customer_id::text as customer_id,
    region_id::text as region_id,
    channel_id::text as channel_id,
    ordered_on::date as ordered_on,
    status::text as status,
    currency::text as currency,
    tax_cents::bigint as tax_cents,
    shipping_cents::bigint as shipping_cents,
    _load_id as source_load_id,
    _source_row as source_row
from {{ source('e1', 'orders') }}
