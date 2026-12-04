# EnterpriseIQ E3 — file implementation and verification

## E3 visual acceptance — 3 December 2026

The original PBIP opened in Power BI Desktop 2.156.951.0. All three redesigned pages rendered through the Microsoft Desktop Bridge. All nine dropdowns, the six bridge rows and the wrapped narratives were visible in the final captures. The 49 visual containers passed bounds and pairwise overlap checks. All 66 field projections resolved, and 24 protected project, model and query assets matched the post-save backup by SHA-256. These include the measure catalog, the 58-measure table, relationship definitions and the saved Desktop query.

Query 03 matched the expected region, channel and product results and all six accounting bridge stages. The North + Web model results for January were €2,575 revenue, €1,015 profit and eight orders. February returned €3,710, €40 and 16. Clearing returned €41,975, €1,055 and 176. The user reported that Desktop refresh and Queries 01–02 passed. The final regression run had 72 passes, three opt-in PostgreSQL tests skipped and zero failures or errors.

E3 is accepted with disclosed interaction limits. The owner confirmed January North + Web in Desktop at €2,575 revenue, €1,015 profit and 39.42% gross margin. A final Desktop Bridge capture showed All in each of the nine slicers and company totals of €41,975 revenue, €1,055 profit and 176 orders. The saved PBIR has no active filter predicates. The February click-through, clear gesture, region/product/customer selections, keyboard navigation and tooltips were not independently exercised. The owner approved proceeding to E4. The installed Bridge exposes state, reload and snapshot methods. It cannot click a dropdown or customer row. [Screenshots and evidence](../reports/e3/README.md) · [Manual check with expected results](../powerbi/README.md#slicer-and-interaction-acceptance)

## Historical Desktop save — 2 December 2026

The pre-change SHA-256 manifest covers 89 files. Comparison with the recovery copy showed 85 byte-identical files. The four changes under `powerbi/` are the measure table, catalog, acceptance query 02 and runbook. All page definitions, visual positions, theme resources, relationships, culture references, lineage tags and the saved Desktop query were preserved. Exact paths are in [the preservation check](../reports/e3/recovery_hardening.json).

The old PBIR checker scanned only quoted TMDL column declarations. It now resolves bindings with the shared quoted/unquoted identifier parser, distinguishes columns from measures, checks native model hashes and compares all 58 expressions, formats and folders against the catalog. The generator creates an isolated comparison project. A regression test changes a slicer position and appends manual model metadata, runs generation twice, then compares every input file byte-for-byte.

The repeat-rate numerator now converts an empty repeat-customer count to zero. A cohort with no active customers still yields BLANK through DIVIDE. Current Period now takes the maximum eligible fact date in the outer selection and returns the first day of that month. This removes the month iterator that evaluated ALLSELECTED inside a second context. The amount measures still apply the shared month to each customer's own sales. Query 02 tests the difference between displaying C004 as a row and selecting C004 explicitly. These are source-backed runtime expectations pending execution in Desktop.

Current results: 13/13 focused tests passed. The full suite had 72 passes, three opt-in mutation tests skipped and zero failures/errors. The existing PostgreSQL container was healthy on port 55432. Read-only four-layer reconciliation and the six warehouse/export comparisons passed. Native TOM parsed 10 tables, six active relationships and 58 measures. All 55 PBIR files, 71 projections and the theme passed, including a cached offline validation run. **E3 Desktop acceptance remains UNVERIFIED.** Follow the [manual procedure](../powerbi/README.md#exact-manual-desktop-verification). The November sections below record earlier saves.

## Desktop compatibility correction — 7 November 2026

The user reported a real opening failure: `The name of the object 'Table' cannot be the reserved string 'Measures'.` The previous metadata parser/schema checks did not enforce this runtime name restriction. The measure table, its partition/file, model table reference, and all 30 affected PBIR visual binding files now use `_Measures`. All 58 DAX names, expressions and formats are unchanged; no measure was deleted or individually renamed. The authoring script performs a backed-up single-file legacy migration and generates only the valid name thereafter. Manual DAX queries use unqualified measures, so they required no changes.

Added `scripts/powerbi_model_checks.py` and `tests/test_e3_compatibility.py`. Both native/Python validation paths now reject `Measures` case-insensitively; Python also checks known Analysis Services device-name restrictions, case-insensitive duplicate tables/columns/measures, column/measure collisions, filename/declaration mismatches and stale/duplicate model table references. No other known reserved-name or duplicate/reference problem was found in the current project. This is not an exhaustive substitute for Desktop runtime validation.

A complete byte-verified pre-fix recovery copy was created at `artifacts/e3/backups/20261107T202330417448Z` before regeneration. Preservation checks confirmed only the intended table/partition/ref/binding rename across project assets. The theme, six relationships, three pages, 49 visual positions/configurations and all 58 financial/analytical measure definitions remained unchanged. A second generation produced identical non-cache project bytes. Exact changed project paths and preservation results are in `reports/e3/compatibility_fix.json`; the complete fix-specific file list is `compatibility_files_changed.txt` in that folder.

Actual tests: pre-fix regression run **6 passed / 1 failed**, with the real model rejected for its reserved name; post-fix compatibility tests **7 passed**; complete suite **66 passed, 3 skipped, 0 failed/errors in 13.36s**. Native TMDL deserialization and 55-file PBIR/theme validation passed again. The three skipped tests still require opt-in mutating PostgreSQL access; E1/E2 business logic and data were untouched. The source-side financial evidence remains applicable because measures and source data did not change. A temporary preservation-comparison assertion used a locale-dependent text read; correcting that check to explicit UTF-8 verified byte/content preservation without changing business expressions.

**Ready for another manual opening test; successful Desktop opening, refresh, DAX execution and rendering remain UNVERIFIED.** No GUI automation, commit or push was performed. Close the previously failed/open instance without saving over the fixed files and reopen `powerbi/EnterpriseIQ.pbip`. If it opens, continue the existing refresh and DAX checks. If another runtime error appears, record its exact text rather than treating these file checks as proof of full compatibility.

Reference for the additional known name restrictions: [Microsoft Analysis Services naming rules](https://learn.microsoft.com/en-us/openspecs/sql_server_protocols/ms-ssas/b9ac4859-2662-44ca-b131-9addd8b953dc). The `Measures` prohibition is confirmed directly by the user's Desktop error and is now a permanent regression rule.

**Status: authored and automated checks PASS; overall E3 acceptance UNVERIFIED pending manual Desktop verification.** Session date: 7 November 2026, Europe/Berlin. Baseline: committed E2 `0b14d7ff91f4c67143f2ea3eee16a40bc18de313`. Nothing was committed, staged, pushed or published during E3.

This resumes the existing interrupted authoring script. The resumed work used repository files, Python, public Microsoft schemas and metadata-only .NET TOM parsing. **No Computer Use, mouse/screen control, Desktop automation, report refresh, DAX engine execution or screenshot generation was performed.**

## Actually implemented

The genuine `powerbi/EnterpriseIQ.pbip`, `EnterpriseIQ.Report` and `EnterpriseIQ.SemanticModel` folder structure is preserved. The original blank page ID, project/semantic-model links, culture, model compatibility and Desktop base-theme resources remain. The model is now populated with ten table definitions, six explicit many-to-one single-direction relationships and 58 DAX measure definitions. PostgreSQL Import is the default; an explicitly named CSV fallback is available as a manual parameter choice.

The atomic reporting fact is existing dbt `fct_sales`, one completed order line with returns already aggregated and cost reversal already applied. Dimensions are customers, products, regions, channels and promotions. A full-year Date table derives from loaded original order dates and links to `Sales.ordered_on`. The additional tables are _Measures, Model Info and a disconnected Profit Bridge. No payment-to-sales/return-event join can multiply revenue in this model. The sales region uses the order snapshot, independent of customer home region.

The measure catalog covers six financial amounts, margin, orders/AOV/units/customers, within-cohort repeat rate, unit return rate, current/previous period variants, growth/profit/margin movements, contributions, deduction/cost ratios, an exact accounting bridge and dynamic narrative text. Monetary inputs remain integer cents; measures display EUR. Percentages are ratios; the explicitly named margin percentage-point movement uses percentage points. Base measures aggregate selected cohorts; current/previous measures anchor to the latest populated selected cohort and immediately preceding calendar month. The current period removes visual dimension-row context using ALLSELECTED, preventing customer rows absent in February from falling back to January. Zero denominators and absent prior months return BLANK.

## Three authored report pages

| Page | Authored content |
|---|---|
| Executive Performance Overview | Current-cohort revenue/profit/margin/orders cards, selected-cohort trend, region/channel comparisons, product economics, calculated management observation |
| Profitability Investigation | Margin/discount/refund indicators, six-step accounting bridge table, product economics, cost/discount/refund trend, regional/channel profit, calculated findings and labeled hypotheses |
| Customer & Channel Intelligence | Customer/order/AOV/repeat cards, customer contribution table, channel comparison, regional purchasing, order pattern and commercial interpretation |

There are **49 visual containers**, including headings, slicers, cards, charts, tables and source/narrative labels, across three 1440×900 canvases. Each has a unique tab order and valid bounds. Date, region and channel slicers are defined on every page. Page tabs provide navigation; cross-page slicer synchronization is not configured. A navy/teal enterprise theme uses Segoe UI typography, restrained accent colors and explicit synthetic/source labeling. Style and bindings are schema-valid; text fit, interactions, tooltips and professional visual appearance require actual rendering inspection.

The profit bridge is deliberately a table rather than an unsupported waterfall-total configuration. It is a reconciled accounting identity, not a causal decomposition. Recommendations to investigate supplier terms, promotion depth and return handling are explicitly hypotheses; volume/mix effects are not presented as isolated causal effects or savings.

## Recoverability and authoring safety

Before each authoring run, the script copies the complete current project, including local caches, into a fresh timestamped ignored folder and verifies every copied byte using SHA-256. No prior backup is reused or deleted. The first genuine blank-project copy is `artifacts/e3/backups/20261107T195723392705Z`, with its adjacent manifest. Later copies preserve intermediate generated versions. The script refuses additional unrecognized tables/pages/user visuals rather than overwriting their work. It has no recursive delete or move operations. Repeated authoring was executed and proved all non-cache project bytes identical, while retaining a new recovery copy.

Backups/local settings/cache files stay ignored and private; their security-binding contents are not copied into release evidence. Recovery instructions are in `powerbi/README.md`. Close the old in-memory report without saving it over the authored files before reopening the project manually.

## Actual checks and commands

```powershell
git status --short
.\.venv-e2\Scripts\python.exe -m py_compile scripts/build_e3_powerbi.py
.\.venv-e2\Scripts\python.exe scripts/build_e3_powerbi.py
.\scripts\validate_e3_tmdl.ps1
.\.venv-e2\Scripts\python.exe scripts/validate_e3_powerbi.py --download-schemas
.\.venv-e2\Scripts\python.exe scripts/validate_e3_powerbi.py
.\.venv-e2\Scripts\python.exe -m pytest -q --junitxml=reports/e3/regression-tests.xml
. .\scripts\e2-env.ps1
.\.venv-e2\Scripts\python.exe -m enterpriseiq.e2 reconcile --output artifacts/e3/e2-readonly-check
.\.venv-e2\Scripts\python.exe scripts/reconcile_e3_sources.py
.\.venv-e2\Scripts\python.exe scripts/capture_e3_evidence.py
```

The installed Power BI executable version was read as 2.156.951.0. Its Microsoft TOM library parsed the full TMDL database: **10 tables, 58 measures and 6 relationships accepted**. This checks TMDL metadata syntax, not execution of DAX or M partitions. Python validated **55 PBIR JSON files**, plus the theme, against the official schemas (zero errors), and checked project links, page references, field bindings, measure reference/dependency cycles, relationships, visual bounds and unique tab orders. Schema resources were downloaded from Microsoft; cached subsequent validation succeeded offline. Theme validation used Microsoft's Desktop 2.156 schema matching the installed release.

Regression result: **59 passed, 3 skipped, 0 failed/errors in 43.48s**. The three skipped tests are opt-in PostgreSQL mutation/reload integration checks; rerunning them would refresh the raw snapshot and require dbt rebuilding. No E1/E2 source or tests were changed. Instead, actual read-only PostgreSQL and the existing E2 four-layer reconciliation were executed and passed. Initial schema downloads/localhost access needed approved execution outside the restricted sandbox; those operations did not control Desktop.

Defects found and fixed in the previously unexecuted script:

- Date-table TMDL property ordering caused a real Microsoft parser indentation error; table properties now precede child objects and parsing passes.
- Re-authoring previously assigned duplicate visual z/tab orders by counting existing folders; deterministic per-page counters now remain stable across runs.
- Current-period measures previously selected each visual row's latest sales month; they now anchor to the selected population's cohort. Exact DAX behavior is still a manual verification requirement.
- Period calculations now filter the complete Date table for current/previous months, clearing date-column filters while retaining business dimensions.
- Narrative text used a large KPI font and calculated findings were not bound on the investigation page. Narrative styles were adjusted, the findings measure was bound, and page bounds/schema checks passed. Visual wrapping remains unverified.
- A transient Python dictionary syntax error introduced while revising narrative styling was corrected before successful execution. No invalid asset set is reported as verified.
- CSV blank optional promotion IDs are explicitly normalized to null; technical columns and raw cents are hidden from report field selection.

## Actual source-side financial checks

The six E3 input CSV exports were compared record-for-record against current PostgreSQL `e2_marts`, all matching: Sales 588, Customers 60, Products 2, Regions 4, Channels 3, Promotions 2. Independent source-side totals match E2 exactly:

| SYNTHETIC EUR except margin | January 2026 | February 2026 |
|---|---:|---:|
| Gross sales | 39,400.00 | 50,450.00 |
| Net revenue | 38,397.50 | 41,975.00 |
| COGS | 23,684.00 | 40,920.00 |
| Gross profit | 14,713.50 | 1,055.00 |
| Gross margin | 38.318901% | 2.513401% |
| Completed orders | 118 | 176 |
| Active customers | 50 | 57 |
| Customers with >=2 cohort orders | 32 | 49 |
| Units sold / returned | 458 / 4 | 735 / 45 |

The source-side February bridge reconciles: EUR 14,713.50 + 11,050 − 5,185 − 2,287.50 − 17,236 = **EUR 1,055**. Dimension group revenue rollups also reconcile. Exact expected group values are in `reports/e3/expected_dimension_totals.csv`.

**These are actual PostgreSQL/export arithmetic checks, not Power BI measure execution results.** Model refresh and mandatory five-KPI DAX reconciliation remain UNVERIFIED. None of the benchmark figures are hard-coded in production measures or visuals; they appear only as manual validation references and actual evidence. DAX validation queries return calculated measures rather than embedding expected results.

## Files and evidence

Project assets: `powerbi/EnterpriseIQ.SemanticModel/definition/{expressions,relationships,model}.tmdl`, ten `tables/*.tmdl`, three Report page definitions with visual folders, the registered custom theme, `powerbi/measure_catalog.json`, `powerbi/README.md` and three manual DAX query files under `powerbi/validation/`. The original `.pbip`, `.pbir`, `.pbism`, platform metadata, database/culture files and base theme are preserved.

Tooling: updated `scripts/build_e3_powerbi.py`; added `validate_e3_tmdl.ps1`, `validate_e3_powerbi.py`, `reconcile_e3_sources.py`, and `capture_e3_evidence.py`. Updated `.gitignore`, root README and execution tracker. Actual structured checks, regression JUnit, source expectations and hash manifest are under `reports/e3/`. No screenshots, fake PBIX, manual completion log or DAX-engine result was fabricated. Runtime `.pbi`, ABF/PBIX files, backups, schema cache, venvs and credentials are ignored.

## Acceptance and manual handoff

| Requirement | Status |
|---|---|
| Genuine project structure and authored file formats | PASS — metadata/schema checks |
| Project opens successfully in Desktop | UNVERIFIED |
| Semantic definitions and six unambiguous relationship metadata | PASS — actual TOM/source checks |
| Model refresh imports E2 data into Power BI | UNVERIFIED |
| 58 DAX definitions and their references | PASS — authored/reference-linted; engine syntax/semantics UNVERIFIED |
| Source-side five-KPI reconciliation and accounting bridge | PASS |
| Power BI five-KPI measure reconciliation | UNVERIFIED |
| Three page files, bindings, bounds and theme | PASS — generated/schema-valid |
| All pages render correctly | UNVERIFIED |
| Slicers, interactions, navigation, readability and tooltips | UNVERIFIED |
| Accounting observations supported; hypotheses labeled | PASS at source/file level; displayed communication UNVERIFIED |
| Recovery copy, reproduction and manual verification documentation | PASS |

**Overall E3: UNVERIFIED, not complete.** The exact remaining steps are in `powerbi/README.md`: close/reopen the PBIP, confirm connection parameters, enter local PostgreSQL credentials yourself if requested, Refresh, verify row counts/relationships, run the three supplied DAX query files, compare the expected outputs, inspect all rendered pages and slicer/page-tab behavior, then record actual results. No manual Power BI steps were attempted under the user's no-GUI restriction.

If the Desktop PostgreSQL connector is blocked, the user can explicitly select `Verified CSV fallback` and the verified export folder in Edit parameters. The dynamic banner will identify that mode. This is not a verified PostgreSQL Desktop connection, and its refresh/rendering also needs manual checks. PostgreSQL itself was reachable and source reconciliation passed; no fallback was activated automatically.

Only after those E3 checks pass should E4 add the deeper investigation workflow: evidence versus hypotheses, justified counterfactual assumptions, uncertainty, and a reproducible management decision report. Do not claim E3 completion or start E4 from the authored files alone.

## Microsoft references

- [Public PBIR report format and schemas](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report)
- [Microsoft TMDL serializer API](https://learn.microsoft.com/en-us/dotnet/api/microsoft.analysisservices.tabular.tmdlserializer)
- [Official versioned theme schemas](https://github.com/microsoft/powerbi-desktop-samples/tree/main/Report%20Theme%20JSON%20Schema)
