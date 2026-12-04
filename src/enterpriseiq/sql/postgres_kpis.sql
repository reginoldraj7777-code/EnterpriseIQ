-- E1 definitions on native PostgreSQL DATE fields.
-- One row per order line before aggregation. Never join raw payments into sales.
-- Returns aggregate first so multiple partial returns cannot multiply sales.
WITH return_totals AS (
 SELECT order_item_id, SUM(refund_cents) AS refunds,
        SUM(CASE WHEN restocked = 1 THEN quantity ELSE 0 END) AS restocked_quantity,
        SUM(quantity) AS returned_quantity
 FROM returns GROUP BY order_item_id
), line_values AS (
 SELECT to_char(o.ordered_on, 'YYYY-MM') AS period,
        i.quantity AS sold_quantity,
        i.quantity * i.unit_price_cents AS gross_sales_cents,
        i.quantity * i.unit_discount_cents AS discounts_cents,
        COALESCE(r.refunds, 0) AS refunds_cents,
        (i.quantity - COALESCE(r.restocked_quantity, 0)) * c.unit_cost_cents AS cogs_cents,
        COALESCE(r.returned_quantity, 0) AS returned_quantity
 FROM order_items i
 JOIN orders o ON o.order_id = i.order_id
 JOIN product_costs c ON c.cost_id = i.cost_id
 LEFT JOIN return_totals r ON r.order_item_id = i.order_item_id
 WHERE o.status = 'completed'
)
SELECT period, SUM(sold_quantity) AS sold_quantity, SUM(returned_quantity) AS returned_quantity,
 SUM(gross_sales_cents) AS gross_sales_cents, SUM(discounts_cents) AS discounts_cents,
 SUM(refunds_cents) AS refunds_cents,
 SUM(gross_sales_cents - discounts_cents - refunds_cents) AS net_revenue_cents,
 SUM(cogs_cents) AS cogs_cents,
 SUM(gross_sales_cents - discounts_cents - refunds_cents - cogs_cents) AS gross_profit_cents
FROM line_values GROUP BY period ORDER BY period;
