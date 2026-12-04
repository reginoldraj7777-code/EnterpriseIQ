with line_net as (
 select order_id, sum(quantity::numeric * (unit_price_cents - unit_discount_cents)) as merchandise,
        sum(quantity::numeric * floor(((unit_price_cents - unit_discount_cents)::numeric *
            (select (config->>'tax_bps')::numeric from {{ source('e1', 'ingestion_runs') }}
             where load_id = i.source_load_id) + 5000) / 10000)) as tax
 from {{ ref('stg_order_items') }} i group by order_id
), captures as (
 select order_id, sum(amount_cents) as captured from {{ ref('stg_payments') }} group by order_id
)
select o.order_id from {{ ref('stg_orders') }} o
left join line_net l on l.order_id = o.order_id
left join captures c on c.order_id = o.order_id
where l.order_id is null or
 (o.status = 'completed' and (coalesce(c.captured,0) <> l.merchandise + o.tax_cents + o.shipping_cents or o.tax_cents <> l.tax))
 or (o.status = 'cancelled' and (coalesce(c.captured,0) <> 0 or o.tax_cents <> 0 or o.shipping_cents <> 0))
