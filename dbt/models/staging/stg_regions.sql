select
    region_id::text as region_id,
    region_name::text as region_name,
    _load_id as source_load_id,
    _source_row as source_row
from {{ source('e1', 'regions') }}
