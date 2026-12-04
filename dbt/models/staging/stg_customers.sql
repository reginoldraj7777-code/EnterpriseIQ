select
    customer_id::text as customer_id,
    region_id::text as region_id,
    segment::text as segment,
    created_on::date as created_on,
    _load_id as source_load_id,
    _source_row as source_row
from {{ source('e1', 'customers') }}
