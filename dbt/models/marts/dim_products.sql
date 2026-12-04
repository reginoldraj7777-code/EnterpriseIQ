-- Grain: one product_id.
select * from {{ ref('stg_products') }}
