{% set summaries = ['customer_performance','channel_performance','regional_performance','product_performance','promotion_performance'] %}
{% for model in summaries %}
select '{{ model }}' as relation_name where
 (select sum(net_revenue_cents) from {{ ref(model) }}) is distinct from
 (select sum(net_revenue_cents) from {{ ref('fct_sales') }})
 or (select sum(cogs_cents) from {{ ref(model) }}) is distinct from
 (select sum(cogs_cents) from {{ ref('fct_sales') }})
{% if not loop.last %}union all{% endif %}
{% endfor %}
