-- Grain: one promotion_id.
select * from {{ ref('stg_promotions') }}
