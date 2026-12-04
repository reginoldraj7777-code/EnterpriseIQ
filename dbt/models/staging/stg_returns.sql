select
    return_id::text as return_id,
    order_item_id::text as order_item_id,
    returned_on::date as returned_on,
    refunded_on::date as refunded_on,
    quantity::bigint as quantity,
    refund_cents::bigint as refund_cents,
    refund_tax_cents::bigint as refund_tax_cents,
    restocked::bigint as restocked,
    _load_id as source_load_id,
    _source_row as source_row
from {{ source('e1', 'returns') }}
