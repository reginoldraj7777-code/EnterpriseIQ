select
    product_id::text as product_id,
    product_name::text as product_name,
    category::text as category,
    list_price_cents::bigint as list_price_cents,
    _load_id as source_load_id,
    _source_row as source_row
from {{ source('e1', 'products') }}
