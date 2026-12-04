-- Grain: one channel_id.
select * from {{ ref('stg_channels') }}
