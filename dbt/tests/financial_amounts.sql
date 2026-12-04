-- Negative profit is valid; negative sales/cost/quantities or over-refunds are not.
select order_item_id
from {{ ref('fct_sales') }}
where gross_sales_cents < 0 or discounts_cents < 0 or refunds_cents < 0 or cogs_cents < 0
   or sold_quantity <= 0 or returned_quantity < 0 or returned_quantity > sold_quantity
   or restocked_quantity < 0 or restocked_quantity > returned_quantity
   or discounts_cents > gross_sales_cents
   or refunds_cents > gross_sales_cents - discounts_cents
   or net_revenue_cents <> gross_sales_cents - discounts_cents - refunds_cents
   or gross_profit_cents <> net_revenue_cents - cogs_cents
