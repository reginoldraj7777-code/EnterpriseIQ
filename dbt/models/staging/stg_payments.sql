select
    payment_id::text as payment_id,
    order_id::text as order_id,
    paid_on::date as paid_on,
    amount_cents::bigint as amount_cents,
    _load_id as source_load_id,
    _source_row as source_row
from {{ source('e1', 'payments') }}
