# EnterpriseIQ E1 data quality — SYNTHETIC

Status: **PASS**
As of: 2026-03-15. Issues: 0.

Policy: reject the whole batch on any error; no partial business totals are published.

| Table | Input rows | Accepted rows |
|---|---:|---:|
| regions | 4 | 4 |
| channels | 3 | 3 |
| customers | 60 | 60 |
| products | 2 | 2 |
| product_costs | 4 | 4 |
| promotions | 2 | 2 |
| orders | 300 | 300 |
| order_items | 599 | 599 |
| payments | 364 | 364 |
| returns | 49 | 49 |

## Findings

No contract, key, relationship, temporal, quantity or financial reconciliation errors detected.

CSV row numbers include the header (first data row = 2). Detailed records and input hashes are in data_quality.json.
