# E3 Power BI evidence · Synthetic commercial data

## Desktop review on 3 December 2026

Power BI Desktop rendered all three pages of the original report. Baseline screenshots showed hidden dropdown controls, truncated titles or narratives, wasted space from duplicate slicer labels, and a bridge total that repeated the opening profit. The redesign gives all nine slicers a visible dropdown, wraps dynamic text, and keeps bridge endpoints distinct from additive movements. The executive page leads with financial KPIs, the profitability page with accounting movements, and the customer page with ranked customer contribution. The final default views fit their titles, narratives and essential fields. The customer and region/channel detail tables scroll vertically.

| Page | Original Desktop capture | Final Desktop capture |
|---|---|---|
| Executive Performance Overview | [Before](visuals/before/Executive%20Performance%20Overview.png) | [After](visuals/after/Executive%20Performance%20Overview.png) |
| Profitability Investigation | [Before](visuals/before/Profitability%20Investigation.png) | [After](visuals/after/Profitability%20Investigation.png) |
| Customer & Channel Intelligence | [Before](visuals/before/Customer%20&%20Channel%20Intelligence.png) | [After](visuals/after/Customer%20&%20Channel%20Intelligence.png) |

[Validation and screenshot fingerprints](visual_acceptance.json) · [Exact changed files](visual_files_changed.txt) · [Desktop DAX results](visual_dax_results.json) · [Final regression results](visual-regression.xml)

The original 89-file project and its later Desktop save each have a separate private, hash-verified recovery copy. The last pre-redesign save is under `artifacts/e3/backups/20261202T231032634186Z`. The PBIR, theme, model and financial checks passed. Query 03 matched 18 dimension rows and six bridge stages. The regression suite passed 72 tests, with three opt-in warehouse mutation tests skipped.

E3 is accepted with disclosed interaction limits. The owner confirmed January North + Web in Desktop at €2,575 revenue, €1,015 profit and 39.42% gross margin. A final Desktop Bridge capture showed All in each of the nine slicers and company totals of €41,975 revenue, €1,055 profit and 176 orders. The saved PBIR has no active filter predicates. The February click-through, clear gesture, region/product/customer selections, keyboard navigation and tooltips were not independently exercised. The owner approved proceeding to E4.

## Earlier engineering checks

The 2 December recovery check is in `recovery_hardening.json`. The recovery run in `regression-tests.xml` records 72 passing tests and three opt-in PostgreSQL mutation tests skipped. The native model validation remains valid for the preserved model. The PBIR report now covers the redesigned pages. `source_reconciliation.json` and `e2_readonly_reconciliation.json` record live read-only warehouse checks.

The November reserved-name fix has separate evidence. `compatibility-before-fix.xml` records the pre-fix real-model rejection (6 pass / 1 fail) and `compatibility-tests.xml` records seven post-fix passes. `compatibility_fix.json` and `compatibility_files_changed.txt` cover that earlier change.

| File | Actual evidence |
|---|---|
| tmdl_validation.json | Installed Microsoft TOM parser accepts ten tables, 58 measures and six relationships |
| pbir_validation.json | Microsoft-schema checks, visual field references, measure dependencies, page links/bounds/tab orders, theme |
| source_reconciliation.json | Six E3 exports match actual PostgreSQL; independent arithmetic and exact E2 comparison |
| e2_readonly_reconciliation.json | Existing E2 four-layer read-only reconciliation rerun |
| expected_dimension_totals.csv | Actual expected region/channel/product/customer/promotion totals for manual DAX comparison |
| regression-tests.xml | Recovery regression suite: 72 passed, 3 skipped, no failures/errors |
| asset_manifest.json | SHA-256 snapshot of authored non-cache project assets and E3 scripts |
| execution_summary.json | Actual automated counts, verified recovery-copy count, and explicit Desktop limitations |

The three skipped tests are opt-in PostgreSQL integration tests that refresh raw snapshots or inject constraints. They were not rerun during this reporting task. Read-only source checks/reconciliation do connect to actual PostgreSQL. Original E1 regression coverage remains included among the passing cases.
