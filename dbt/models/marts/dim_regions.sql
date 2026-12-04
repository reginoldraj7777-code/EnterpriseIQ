-- Grain: one region_id.
select * from {{ ref('stg_regions') }}
