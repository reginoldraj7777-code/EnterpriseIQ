-- Grain: one customer_id.
select * from {{ ref('stg_customers') }}
