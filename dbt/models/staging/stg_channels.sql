select
    channel_id::text as channel_id,
    channel_name::text as channel_name,
    _load_id as source_load_id,
    _source_row as source_row
from {{ source('e1', 'channels') }}
