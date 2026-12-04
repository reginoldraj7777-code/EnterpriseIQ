select
    cost_id::text as cost_id,
    product_id::text as product_id,
    valid_from::date as valid_from,
    valid_to::date as valid_to,
    unit_cost_cents::bigint as unit_cost_cents,
    _load_id as source_load_id,
    _source_row as source_row
from {{ source('e1', 'product_costs') }}
