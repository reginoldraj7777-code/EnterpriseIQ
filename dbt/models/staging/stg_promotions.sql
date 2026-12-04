select
    promotion_id::text as promotion_id,
    promotion_name::text as promotion_name,
    valid_from::date as valid_from,
    valid_to::date as valid_to,
    discount_bps::bigint as discount_bps,
    _load_id as source_load_id,
    _source_row as source_row
from {{ source('e1', 'promotions') }}
