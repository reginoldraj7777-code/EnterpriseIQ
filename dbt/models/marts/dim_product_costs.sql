-- Grain: one cost_id.
select * from {{ ref('stg_product_costs') }}
