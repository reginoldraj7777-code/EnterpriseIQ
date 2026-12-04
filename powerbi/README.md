# EnterpriseIQ E3 Power BI assets — SYNTHETIC

The original project opened in Desktop 2.156.951.0 on 3 December 2026. All three redesigned pages rendered. The saved model, including its 58 measures, matches the recovery copy. The user previously verified PostgreSQL refresh, Query 01 and all six Query 02 results. Query 03 and North + Web were checked against the Desktop model. E3 is accepted with disclosed interaction limits. The owner confirmed January North + Web in Desktop at €2,575 revenue, €1,015 profit and 39.42% gross margin. A final Desktop Bridge capture showed All in each of the nine slicers and company totals of €41,975 revenue, €1,055 profit and 176 orders. The saved PBIR has no active filter predicates. The February click-through, clear gesture, region/product/customer selections, keyboard navigation and tooltips were not independently exercised. The owner approved proceeding to E4. [Rendered pages and evidence](../reports/e3/README.md)

The public release leaves the optional CSV folder parameter empty. Set it to the absolute export folder on your own machine before using CSV fallback. PostgreSQL is the default. Historical preservation hashes refer to the approved milestone snapshot.

## Model

Import mode defaults to PostgreSQL `127.0.0.1:55432`, database `enterpriseiq`, schema `e2_marts`. Tables: Sales (one completed order line), Customers, Products, Regions, Channels, Promotions, Date, _Measures, Model Info, and disconnected Profit Bridge. Six active many-to-one relationships filter Sales from dimensions in one direction. Customer home region is not connected to sales region, avoiding an ambiguous filter path. The proper date table spans full years covering loaded orders and relates to the original order date.

Sales already contains refunds aggregated to the original line and original-cost restocking adjustments. Payment and return events are not rejoined into the model. Money is imported as exact integer cents and measures convert to EUR. Completed Orders uses distinct order IDs; customer counts are distinct; repeat rate counts customers with at least two completed orders in the selected cohort, divided by active customers. Return Rate is returned units / sold units. These are not retention, churn, CLV or acquisition measures.

The 58 authored measures and their complete DAX are in `measure_catalog.json` and `EnterpriseIQ.SemanticModel/definition/tables/_Measures.tmdl`. Base measures sum the selected date range. Current/previous measures select the latest populated month within the user's selection and its immediately preceding calendar month, preserving business filters. The current month is stable across visual dimension rows; a customer absent in February must not silently fall back to January. A missing prior cohort or zero denominator yields BLANK. Regional/channel/product contributions use the selected dimension population as denominator, retaining other filters. Percentages are ratios; only the explicitly named margin percentage-point measure multiplies the difference by 100.

## Pages

1. Executive Performance Overview: current-cohort cards, selected-cohort revenue/profit trend, region/channel comparisons, product economics, and calculated observations.
2. Profitability Investigation: exact accounting bridge table, product and region/channel profitability, costs/discounts/refunds, calculated findings and explicitly labeled investigation hypotheses. The bridge is a table rather than an incorrectly totaled waterfall.
3. Customer & Channel Intelligence: activity, orders, AOV, within-cohort repeat rate, customer contribution, regional purchasing and channel economics.

Date, region and channel slicers appear on each page. Built-in page tabs provide navigation. Slicer synchronization across pages is not configured: each page's selection is independent. Titles disclose current versus selected-cohort metrics. The source-mode banner is a measure, so an explicitly chosen CSV fallback is labeled. All pages carry a synthetic-data label. All nine dropdowns are visible in the captured default state. Multi-row tables scroll vertically. Each page uses local filters.

## Reproduce file checks (no Desktop automation)

Preserve unsaved Desktop work before editing report definitions. Run these checks from the repository root.

```powershell
.\scripts\validate_e3_tmdl.ps1
.\.venv-e2\Scripts\python.exe scripts/validate_e3_powerbi.py --download-schemas
. .\scripts\e2-env.ps1
.\.venv-e2\Scripts\python.exe scripts/reconcile_e3_sources.py
```

The first schema run needs the public Microsoft schemas. Later runs use the cache in `artifacts/e3/schemas`. The native TOM check parses the saved metadata. The PBIR check compares the native measure expressions, formats and folders with the catalog, checks bindings, and requires matching TMDL file hashes.

The working project is the Desktop save under `powerbi/`. Running `scripts/build_e3_powerbi.py` creates a fresh comparison copy under `artifacts/e3/previews/` and prints its path. Compare individual changes before applying any to the working save. Opening or validating the report requires no generation step.

The complete pre-hardening Desktop save is `artifacts/e3/backups/20261202T162055157394Z`. Its adjacent SHA-256 manifest covers all 89 files, including the saved DAX query, manual report positions and Desktop-local files.

Backup copies include `.pbi` cache/local settings and are private, ignored runtime artifacts. The first original copy is `artifacts/e3/backups/20261107T195723392705Z`; adjacent manifests contain source hashes. To recover, close Desktop, move the current `powerbi` folder aside, and copy the desired complete timestamped backup back as `powerbi`. Preserve the current folder rather than deleting it. Do not commit `.pbi`, `.abf`, `.pbix`, credentials, recovery copies or schema/runtime caches.

## Exact manual Desktop verification

For the December redesign, go directly to **Slicer and interaction acceptance** below. Steps 1–9 document the full procedure for future changes.

1. Open `powerbi/EnterpriseIQ.pbip` in the installed Power BI Desktop 2.156.x or a compatible newer release. Confirm the three named pages and ten tables appear. If it reports a format/model error, record that error and stop; file validation alone does not establish successful opening.
2. In **Home → Transform data → Edit parameters**, check `ConnectionMode = PostgreSQL`, `PgServer = 127.0.0.1:55432`, and `PgDatabase = enterpriseiq`. Keep credentials out of the parameter values and project definitions.
3. Confirm the existing E2 PostgreSQL container is running. Click **Refresh**. If prompted for PostgreSQL database authentication, enter the local username/password from the ignored `.env.e2` directly into Desktop. Do not paste the password into chat or tracked files. Record any connector/encryption/authentication error rather than treating it as a successful refresh.
4. Verify Sales has 588 rows and dimension counts are Customers 60, Products 2, Regions 4, Channels 3 and Promotions 2. Verify the six relationships are active, many-to-one and single-direction toward Sales. Confirm Date is recognized as the date table with its unique Date column; use **Mark as date table → Date** manually if Desktop does not recognize its metadata.
5. Open **DAX query view**. Paste/run `validation/01_financial_reconciliation.dax`. Compare every populated month with `../reports/e3/source_reconciliation.json`: January gross sales 39,400; net revenue 38,397.50; COGS 23,684; gross profit 14,713.50; margin 38.318901%. February: 50,450; 41,975; 40,920; 1,055; 2.513401%. Currency tolerance: one displayed cent must not differ; compare rounded six-decimal percentage outputs exactly.
6. Run every EVALUATE block in `validation/02_filter_and_empty_checks.dax` in DAX query view. Require one row from each block and TRUE in every returned Pass column. February compares with January. January's prior revenue/growth are BLANK. In March, revenue, margin, cohort and repeat rate are BLANK. With January and February selected and all customers eligible, the **C004 visual row** anchors to 1 February, current revenue is BLANK and previous revenue is €535. With an **explicit C004 selection** and the same two months, the latest populated month is 1 January and current revenue is €535. January East + Store has seven customers, seven orders and **numeric 0%** repeat rate.
7. Run `validation/03_dimensions_and_bridge.dax`. Compare dimension totals with `../reports/e3/expected_dimension_totals.csv`. The February bridge in EUR must be: previous profit 14,713.50; gross sales change +11,050; discount effect −5,185; refund effect −2,287.50; COGS effect −17,236; ending profit 1,055. Intermediate cumulative values must reconcile. Summed order/customer counts across overlapping product/channel groups are not necessarily additive.
8. Render all three pages. Check currency/percentage formats, legends, chart/table titles, table scrolling, bridge order, narrative wrapping, no clipped labels, and visible synthetic/source labels. Check page tabs and each page's date/region/channel slicers. Ctrl-select/clear slicers; select a region, channel, product and customer and check cross-filter behavior. Check no-data selections and tooltips. Check that default cards show the latest populated cohort while trend charts show the selected date range. Fix/report any visual or measure error; do not infer rendering from schemas.
9. Record the actual query outputs and manual pass/fail results in `../reports/e3/manual_verification.md` (no such completion record is fabricated here). Only capture screenshots after real rendering. Save the genuine PBIP after successful verification, retaining `.pbi` and credentials outside Git. Do not publish or commit automatically.

### Slicer and interaction acceptance

Start each page with all slicers clear. Choose North and Web, then change the month from January to February. Check the values shown by that page’s cards, table or trend. The dates are order cohorts and amounts are synthetic EUR.

| North + Web | Net revenue | Gross profit | Gross margin | Orders | Active customers | Repeat purchase rate |
|---|---:|---:|---:|---:|---:|---:|
| January 2026 | 2,575.00 | 1,015.00 | 39.42% | 8 | 6 | 16.7% |
| February 2026 | 3,710.00 | 40.00 | 1.08% | 16 | 8 | 62.5% |

On Executive Overview check revenue, profit and orders. On Profitability Investigation check margin and the bridge. On Customer & Channel check orders, active customers and repeat rate. With North + Web still set, clear only the month. Latest-month cards should retain February, and the trend should again include both months. Clear region and channel to restore February company revenue €41,975, gross profit €1,055 and 176 orders. Each page has local slicers, so repeat the selections on each page. Click a region bar or customer row, record which visuals filter or highlight, then clear the selection. Check the theme, labels and tooltips at the intended demo size. For each discrepancy record the page, visual, selections, expected and displayed values, and Desktop version.

With February selected and other slicers cleared, use these three cross-filter checks. Clear each selection before moving on.

1. On Executive Performance Overview select the North bar. The February revenue and profit trend should show €7,480 and €96.
2. On Profitability Investigation select Synthetic everyday kit in the profit-change chart. The bridge should end at a loss of €272.
3. On Customer & Channel Intelligence select C026 in the contribution table. Orders by month should show nine February orders. Clearing the row should restore 176.

Check the dropdowns without focus mode and use the clear control or Select all to restore All. Verify the three page tabs, hover tooltips and keyboard focus at the presentation size. Record the observed results before signing off.

## Explicit temporary fallback

If the **Desktop PostgreSQL connector** is blocked, set `ConnectionMode = Verified CSV fallback` and `ExportFolder` to the absolute path of `artifacts/e2/exports`, then Apply/Refresh. That folder must contain the six `SYNTHETIC_*.csv` inputs. Regenerate E2 exports with its capture script after any E2 data change, and rerun the source comparison first. The banner must show the fallback mode. This demonstrates importing verified E2 exports; it does **not** verify Desktop PostgreSQL connectivity. CSV refresh and all manual measure/rendering checks still need to be performed. No fallback was automatically activated.

## Refresh/recognition contract

Refresh from the existing reconciled E2 warehouse. Rebuild E2 only when its input snapshot changes or its own checks require it. Snapshot returns are observed through 15 March 2026 and attributed back to original order month. Taxes/shipping are excluded, cancellations are absent from Sales, restocked units reverse original cost, and non-restocked units retain cost. When changing the scenario/cutoff, update the observation labels and validate again. The bridge quantifies accounting movements. Supplier, promotion and returns recommendations remain hypotheses.
