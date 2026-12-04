# Synthetic revenue growth / margin decline scenario

## Controlled design

This is a deliberately constructed, reproducible demonstration, not a measured business trend. The approved configuration uses seed 42, EUR and a 15 March 2026 observation cutoff. Orders fall on days 1–28 of January and February 2026. The same seeded stream controls account/channel selection, line counts, quantities, cancellation, promotions, returns and split payments.

| Generator assumption | January baseline | February comparison |
|---|---:|---:|
| Generated orders (including cancellations) | 120 | 180 |
| Lines per order | Uniform integer 1–3 | Uniform integer 1–3 |
| Units per line | Uniform integer 1–3 | Uniform integer 1–3 |
| Premium-product probability per line | 70% | 35% |
| Premium list price | EUR 100 | EUR 100 |
| Everyday list price | EUR 50 | EUR 50 |
| Premium unit cost | EUR 60 | EUR 82 |
| Everyday unit cost | EUR 32 | EUR 44 |
| Probability a line gets a promotion | 35% | 80% |
| Promotion discount | 5% | 15% |
| Probability of a one-unit return per completed line | 3% | 12% |
| Cancellation probability per order | 4% | 4% |
| Restock probability per return | 80% | 80% |
| Split-capture probability per completed order | 25% | 25% |

These are configured probabilities in code, not realized sample percentages. The two products, sixty accounts, four regions and three channels are intentionally small enough for inspection. Customers predate the orders. Captures occur one day after orders. Returns occur 3–9 days after orders and refunds one day after returns. There is no random dependence on current time or internet data.

Higher order volume is intended to outweigh the lower-price mix and higher deductions in revenue. Unit cost inflation, deeper/more frequent promotions, lower-price mix and additional returns compress gross margin. The fixed-seed default is tested for both revenue growth and margin decline. Changing the seed/counts is allowed but does not promise the same magnitude or even direction for every small realization; the E1 gate refers to the approved default.

## Actually generated evidence

1,387 rows across ten tables: 4 regions, 3 channels, 60 customers, 2 products, 4 product-cost versions, 2 promotions, 300 orders, 599 lines, 364 captures, 49 refunded returns.

| Metric (SYNTHETIC EUR) | January | February |
|---|---:|---:|
| Gross sales | 39,400.00 | 50,450.00 |
| Discounts | 657.50 | 5,842.50 |
| Merchandise refunds | 345.00 | 2,632.50 |
| Net revenue | 38,397.50 | 41,975.00 |
| COGS | 23,684.00 | 40,920.00 |
| Gross profit | 14,713.50 | 1,055.00 |
| Gross margin | 38.318901% | 2.513401% |

These values come from the executed pipeline and exactly reconcile between Python source calculations and SQL. See `reports/evidence/kpis.json` and `run_manifest.json` for machine-readable evidence.

## Interpretation and limits

The synthetic observation is that higher revenue coexists with sharply lower gross profit and margin. Known generator mechanisms make cost and promotion policy natural investigation targets. E1 does not estimate each driver's separate contribution, prove real-world causality, quantify an intervention, recommend an optimal discount, or claim commercial savings. E4 can investigate those questions explicitly.

The return adjustment uses an as-of view and back-attributes refunds to order month. February has less time to mature, though all generated return events finish before the cutoff. The generator assumes no later returns; it does not estimate future returns or correct real cohort censoring. Flat synthetic tax, no shipping tax, only settled captures, two products, static catalog prices, uniform customer selection and no stock constraints simplify real commerce. There are no supplier invoices, overhead expenses, budget data, inventory valuation ledger or external market shocks. The dataset proves the defined retail foundation, not SaaS, finance or HR coverage.
