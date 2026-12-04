-- Grain: exactly one completed order_item_id, retaining source load lineage.
select *, gross_sales_cents - discounts_cents - refunds_cents as net_revenue_cents,
       gross_sales_cents - discounts_cents - refunds_cents - cogs_cents as gross_profit_cents
from {{ ref('int_sales_lines') }}
