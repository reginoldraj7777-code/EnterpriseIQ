# KPI dictionary — E1 merchandise economics

All measures use **synthetic EUR cents** and completed orders only. Aggregate at order-line grain, then order-month cohort. Let each included line have quantity `q`, unit price `p`, unit discount `d`, original effective unit cost `c`, total refunded merchandise cents `r`, and restocked returned units `s`.

| Metric | Exact formula in cents (unless stated) | Business interpretation |
|---|---|---|
| Gross sales | `SUM(q * p)` | Completed merchandise sales before discounts and returns |
| Discounts | `SUM(q * d)` | Per-unit promotion discounts on completed lines |
| Returns/refunds | `SUM(r)` | Merchandise refund amount; tax refund excluded |
| Net revenue | `Gross sales - Discounts - Returns/refunds` | Realized merchandise revenue for the order cohort |
| Cost of goods sold | `SUM((q - s) * c)` | Original cost less cost recovered by sellable restocking |
| Gross profit | `Net revenue - COGS` | Merchandise contribution before operating costs |
| Gross margin percentage | `100 * Gross profit / Net revenue` | Ratio of aggregated totals; NULL when net revenue is zero |

The five mandatory KPIs are gross sales, net revenue, COGS, gross profit and gross margin percentage. Discounts, refunds and unit counts are supporting diagnostics. Percentages are decimal strings rounded half up to six decimal places in JSON; use `N/A` for undefined margin. Never average line-level margins to obtain total margin. A negative profit/margin is permitted and must not be clipped.

## Recognition and exclusions

- **Discounts:** one optional promotion per line; `d = round_half_up(p * discount_bps / 10000)`, or zero without a promotion. Quantity multiplies the rounded unit discount. No coupons outside the promotion table, stacked discounts or invoice-level allocations in E1.
- **Returns:** each return is already refunded by the configured cutoff. `refund_cents = returned_quantity * (p - d)`. Cumulative returned units cannot exceed purchased units. Refunds are attributed back to the original order month, even if returned in the following month. This is an observed, as-of cohort view, not ledger-period revenue recognition or an allowance for unobserved future returns.
- **COGS:** the line's cost version must match product and order date. A restocked unit reverses its original cost; an unsellable/non-restocked return retains cost. Reverse logistics, write-downs and handling fees are not separately modeled. The effective cost is a scenario assumption, not FIFO/weighted-average inventory accounting.
- **Cancellations:** excluded from gross sales, discounts, refunds, COGS and profit. Cancelled order lines remain for traceability. Captures and returns on cancelled orders are rejected; taxes and shipping must be zero.
- **Taxes:** synthetic flat 19% parameter applied per discounted unit, rounded half up to cents, then multiplied by quantity. Original tax is held on orders, refund tax on returns. Both are excluded from revenue and COGS. This is a modeling simplification, not tax advice or an implementation of German tax compliance.
- **Shipping:** captured shipping fees (EUR 4.90 for generated completed orders) are excluded from all five merchandise KPIs. No shipping tax, shipping refund, shipping cost or delivery-cost margin is modeled.
- **Currency:** EUR only; mixed currencies and FX conversion are unsupported and rejected. Integer money values mean cents, not euros. Decimal currency inputs such as `10.50` are rejected.
- **Payments:** one row per successful capture. Sum of captures must equal original discounted merchandise + original tax + shipping. Returns are separate refund movements, not negative captures. Pending payments, chargebacks, store credits and refund-to-payment allocation are outside E1.

## Reconciliation and double-counting protection

SQL returns are aggregated to one record per line before joining. Costs and orders have unique keys. Payments never join into the KPI sales query. Python independently adds line sales and costs, then applies return movements. The pipeline requires exact equality of all monetary values, unit counts and rounded percentages across Python and SQL. The currency tolerance is **zero cents**.

The hand-calculated fixture sells two EUR 100 units with EUR 5 unit discounts, cost EUR 60 each. One unit is refunded/restocked in the next month. Gross sales = EUR 200; discounts = EUR 10; refunds = EUR 95; net revenue = EUR 95; COGS = EUR 60; gross profit = EUR 35; margin = 36.842105%. Two payment captures and a separate cancelled order must not inflate these results. If the returned unit is not restocked, COGS remains EUR 120 and gross profit becomes EUR -25. Full restocked return produces zero revenue/cost and undefined margin.
