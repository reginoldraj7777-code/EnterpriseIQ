{% set tables = ['regions','channels','customers','products','product_costs','promotions','orders','order_items','payments','returns'] %}
with checks as (
{% for table in tables %}
 select '{{ table }}' as relation_name,
   (select count(*) from {{ source('e1', table) }}) as source_count,
   (select count(*) from {{ ref('stg_' ~ table) }}) as staged_count,
   (select (row_counts->>'{{ table }}')::bigint from {{ source('e1','ingestion_runs') }}
    where load_id = (select min(_load_id::text)::uuid from {{ source('e1','orders') }})) as expected_count
 {% if not loop.last %}union all{% endif %}
{% endfor %}
)
select * from checks where source_count <> staged_count or source_count <> expected_count or expected_count is null
