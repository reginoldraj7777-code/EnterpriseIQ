# E1 data dictionary

E2 additions (native PostgreSQL types, raw load metadata, dbt model grains and reporting measures) are defined in `12_E2_SEMANTIC_MODEL.md`. The source-field meanings below are unchanged.

Every table is synthetic. All identifiers are nonempty TEXT; every primary key is unique and non-null. Fields are mandatory unless explicitly marked optional. All date fields are strict `YYYY-MM-DD`, on/after 2000-01-01 and on/before configured `as_of_date`. Validity endpoints are inclusive. Monetary fields are nonnegative integer **EUR cents** unless a stricter rule is stated. Quantities are whole units. Text fields are trimmed during validation. Numeric inputs must be integer strings; decimals, NaN and infinities are invalid. Absolute integer input values above 10^12 are rejected as out of contract; this is an input guard, not a certified maximum batch size.

## Regions — one region per region_id

| Field | Type / constraint | Meaning |
|---|---|---|
| region_id | TEXT PK | Synthetic region code |
| region_name | TEXT | North/South/East/West in generated data |

## Channels — one channel per channel_id

| Field | Type / constraint | Meaning |
|---|---|---|
| channel_id | TEXT PK | Synthetic sales-channel code |
| channel_name | TEXT | Web, Store or Marketplace in generated data |

## Customers — one account per customer_id

| Field | Type / constraint | Meaning |
|---|---|---|
| customer_id | TEXT PK | Synthetic account identifier; no personal information |
| region_id | TEXT FK → regions | Home-region attribution |
| segment | TEXT: consumer / business | Synthetic account segment |
| created_on | DATE | Registration date; cannot follow its orders |

## Products — one catalog SKU per product_id

| Field | Type / constraint | Meaning |
|---|---|---|
| product_id | TEXT PK | Synthetic SKU |
| product_name | TEXT | Human-readable synthetic label |
| category | TEXT | Premium / Everyday in generated data |
| list_price_cents | INTEGER > 0 | Catalog reference price; actual sold-price snapshot is on the line |

## Product costs — one SKU validity interval per cost_id

| Field | Type / constraint | Meaning |
|---|---|---|
| cost_id | TEXT PK | Historical cost-version identifier |
| product_id | TEXT FK → products | Costed SKU |
| valid_from | DATE | First eligible order date |
| valid_to | DATE >= valid_from | Last eligible order date |
| unit_cost_cents | INTEGER >= 0 | Original merchandise cost per sold unit |

Cost intervals for the same product cannot overlap. Each line's selected cost must match both product and order date. The model supports gaps only if no line uses a missing period.

## Promotions — one offer validity interval per promotion_id

| Field | Type / constraint | Meaning |
|---|---|---|
| promotion_id | TEXT PK | Offer identifier |
| promotion_name | TEXT | Offer label |
| valid_from | DATE | First eligible order date |
| valid_to | DATE >= valid_from | Last eligible order date |
| discount_bps | INTEGER 0–10000 | Percentage in basis points: 500 = 5% |

Different promotions may overlap; a line selects at most one. Applied discount must match the active promotion rate after per-unit rounding.

## Orders — one order per order_id

| Field | Type / constraint | Meaning |
|---|---|---|
| order_id | TEXT PK | Commercial order identifier |
| customer_id | TEXT FK → customers | Buying account |
| region_id | TEXT FK → regions | Sales-region snapshot, not derived by joining current customer data |
| channel_id | TEXT FK → channels | Selling channel |
| ordered_on | DATE | Business order date and KPI cohort basis |
| status | TEXT: completed / cancelled | Completed is the revenue eligibility state in this simplified model |
| currency | TEXT: EUR | Currency of all related amounts |
| tax_cents | INTEGER >= 0 | Original merchandise tax total; zero on cancellation |
| shipping_cents | INTEGER >= 0 | Original shipping fee; zero on cancellation |

Every order has at least one line. Total captured payment must exactly equal discounted merchandise plus original tax plus shipping for completed orders. Cancellation has no captures/returns.

## Order items — one line per order_item_id

| Field | Type / constraint | Meaning |
|---|---|---|
| order_item_id | TEXT PK | Line identifier |
| order_id | TEXT FK → orders | Parent order |
| product_id | TEXT FK → products | Sold SKU |
| cost_id | TEXT FK → product_costs | Applied historical unit cost |
| promotion_id | Optional TEXT FK → promotions | Blank means no promotion and zero discount |
| quantity | INTEGER > 0 | Ordered whole units |
| unit_price_cents | INTEGER > 0 | Original unit sale price before promotion |
| unit_discount_cents | INTEGER 0–unit_price_cents | Rounded per-unit discount |

Price is a sale snapshot; the generator uses the catalog price, but ingestion does not require historical sale prices to equal the current catalog. Multiple lines may have the same product/order pair.

## Payments — one settled capture per payment_id

| Field | Type / constraint | Meaning |
|---|---|---|
| payment_id | TEXT PK | Capture identifier |
| order_id | TEXT FK → orders | Completed order being settled |
| paid_on | DATE >= ordered_on | Capture business date |
| amount_cents | INTEGER > 0 | Captured amount including original tax/shipping |

Multiple captures per order are valid; matching amount/date alone is not a duplicate identifier. Failed/pending transactions and card/account details are absent.

## Returns — one refunded partial return per return_id

| Field | Type / constraint | Meaning |
|---|---|---|
| return_id | TEXT PK | Refunded-return event identifier |
| order_item_id | TEXT FK → order_items | Returned original line |
| returned_on | DATE >= ordered_on | Merchandise return date |
| refunded_on | DATE >= returned_on | Completed refund date |
| quantity | INTEGER > 0 | Returned units; cumulative per line <= sold units |
| refund_cents | INTEGER >= 0 | Units × original discounted unit price, excluding tax/shipping |
| refund_tax_cents | INTEGER >= 0 | Units × original rounded per-unit tax |
| restocked | INTEGER: 0 / 1 | 1 reverses original cost for all units in this event; 0 keeps cost |

An event cannot mix sellable/non-sellable units; split it into separate events. Returns on cancelled orders are invalid. The schema records completed refund amounts directly; it is not a separate payments/refunds accounting ledger.

## Metadata and outputs

`source/manifest.json` identifies synthetic origin, generator version, config and source hashes. `run_manifest.json` adds loaded row counts, reconciliation status and canonical logical database hash. `data_quality.json` includes accepted/input counts and structured errors. `kpis.json` stores integer monetary totals, six-decimal percentage strings or null, currency, cutoff and cohort basis. `verification.json` stores the actual execution timestamp, environment version, repeatability checks and dirty-fixture outcomes.
