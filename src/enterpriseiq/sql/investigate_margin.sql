-- One row per completed sales line. Returns and restocking already belong to this grain.
SELECT s.period, s.order_item_id, s.order_id, s.source_load_id, s.currency,
       p.product_name AS product, r.region_name AS region, ch.channel_name AS channel,
       c.segment, CASE WHEN s.promotion_id IS NULL THEN 'No offer' ELSE 'Promoted' END AS promotion,
       s.sold_quantity, s.returned_quantity, s.restocked_quantity, s.unit_cost_cents,
       s.unit_price_cents, s.unit_discount_cents, s.gross_sales_cents, s.discounts_cents,
       s.refunds_cents, s.cogs_cents, s.net_revenue_cents, s.gross_profit_cents
FROM e2_marts.fct_sales s
LEFT JOIN e2_marts.dim_products p ON s.product_id = p.product_id
LEFT JOIN e2_marts.dim_regions r ON s.region_id = r.region_id
LEFT JOIN e2_marts.dim_channels ch ON s.channel_id = ch.channel_id
LEFT JOIN e2_marts.dim_customers c ON s.customer_id = c.customer_id
WHERE s.period IN (%s, %s)
ORDER BY s.period, s.order_item_id
