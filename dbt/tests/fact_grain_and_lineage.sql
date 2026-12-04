select 'fact_count' as issue where
 (select count(*) from {{ ref('fct_sales') }}) <>
 (select count(*) from {{ ref('stg_order_items') }} i join {{ ref('stg_orders') }} o using(order_id) where o.status='completed')
union all
select 'load_lineage' as issue from {{ ref('fct_sales') }} f
join {{ source('e1','order_items') }} i using(order_item_id)
where f.source_load_id <> i._load_id
