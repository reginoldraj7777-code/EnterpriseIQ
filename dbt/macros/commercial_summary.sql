{% macro commercial_summary(keys) %}
select {{ keys | join(', ') }},
       count(distinct order_id) as order_count,
       sum(sold_quantity) as sold_quantity,
       sum(returned_quantity) as returned_quantity,
       sum(gross_sales_cents) as gross_sales_cents,
       sum(discounts_cents) as discounts_cents,
       sum(refunds_cents) as refunds_cents,
       sum(net_revenue_cents) as net_revenue_cents,
       sum(cogs_cents) as cogs_cents,
       sum(gross_profit_cents) as gross_profit_cents,
       round(100.0 * sum(gross_profit_cents) / nullif(sum(net_revenue_cents), 0), 6) as gross_margin_pct,
       round(sum(net_revenue_cents) / nullif(count(distinct order_id), 0), 6) as average_order_value_cents,
       round(100.0 * sum(returned_quantity) / nullif(sum(sold_quantity), 0), 6) as unit_return_rate_pct
from {{ ref('fct_sales') }}
group by {{ keys | join(', ') }}
{% endmacro %}
