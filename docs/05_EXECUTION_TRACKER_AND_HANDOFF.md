# EnterpriseIQ execution tracker and handoff

Milestone commit IDs and recovery paths below identify private development snapshots. The public release starts its own history at v1.0.0.

## Public release verification

GitHub published the annotated v1.0.0 tag at `f6492b84f3e2721a3cb1a1531fb2ae19bc7e4200`. The push-triggered workflow passed 95 Python tests and 183 dbt tests, built 28 models, reconciled all four financial layers and uploaded the verification artifact. At the 4 December 2026 release check, GitHub listed zero scheduled runs. [Release](https://github.com/reginoldraj7777-code/EnterpriseIQ/releases/tag/v1.0.0) · [Hosted run 47440963164](https://github.com/reginoldraj7777-code/EnterpriseIQ/actions/runs/47440963164)

## E5 local release and final audit · 4 December 2026

E4 was approved and committed locally at `8327c45b501f091478b3dee23b06149a4bb53cf8`. E5 adds an isolated public-data forecast and anomaly review, a disposable end-to-end release runner, GitHub workflow, Excel forecast scorecard, case study, demonstration and cold-start guide. Model selection used 2015–19, calibration used 2020–22 and the 2023–25 holdout contained 36 monthly forecasts. The selected seasonal baseline achieved 7.17% WAPE.

A fresh Python 3.12 environment and source copy passed all 95 regression tests, 183 dbt tests and four-layer reconciliation. The exported E4 report matched after accounting for the new load ID. The original demonstration warehouse retained its accepted load and 588 completed lines. At this local checkpoint, hosted CI and publication were pending. [Local build evidence](../reports/e5/clean-build.json) · [Final audit](15_RELEASE_AUDIT.md)

## E3 release and E4 investigation · 3 December 2026

E3 was accepted locally at `002cec3687cc2d70a833e9ae89aadac50f4524cb`. All nine slicers showed All on the final state check. January North + Web was confirmed manually. Other interactions carry the limitations recorded below.

**E4 acceptance passed.** The investigation reads the existing dbt marts, reconciles both months, allocates profit movements across five dimensions, reprices current units at baseline costs, and exports a management decision with a discount pilot and demand sensitivity. It ran company-wide and for North + Web. The default report was reproduced and its scenario results checked independently in PostgreSQL. The regression suite passed 84 tests with three opt-in PostgreSQL mutation tests skipped. The project owner accepted the E4 decision report, calculations and verification evidence for local release. [Decision brief](../reports/e4/decision_report.md) · [Commands and evidence](../reports/e4/README.md)

## E3 visual acceptance — 3 December 2026

The original PBIP opened in Power BI Desktop 2.156.951.0. All three redesigned pages rendered through the Microsoft Desktop Bridge. All nine dropdowns, the six bridge rows and the wrapped narratives were visible in the final captures. The 49 visual containers passed bounds and pairwise overlap checks. All 66 field projections resolved, and 24 protected project, model and query assets matched the post-save backup by SHA-256. These include the measure catalog, the 58-measure table, relationship definitions and the saved Desktop query.

Query 03 matched the expected region, channel and product results and all six accounting bridge stages. The North + Web model results for January were €2,575 revenue, €1,015 profit and eight orders. February returned €3,710, €40 and 16. Clearing returned €41,975, €1,055 and 176. The user reported that Desktop refresh and Queries 01–02 passed. The final regression run had 72 passes, three opt-in PostgreSQL tests skipped and zero failures or errors.

E3 is accepted with disclosed interaction limits. The owner confirmed January North + Web in Desktop at €2,575 revenue, €1,015 profit and 39.42% gross margin. A final Desktop Bridge capture showed All in each of the nine slicers and company totals of €41,975 revenue, €1,055 profit and 176 orders. The saved PBIR has no active filter predicates. The February click-through, clear gesture, region/product/customer selections, keyboard navigation and tooltips were not independently exercised. The owner approved proceeding to E4. The installed Bridge exposes state, reload and snapshot methods. It cannot click a dropdown or customer row. [Screenshots and evidence](../reports/e3/README.md) · [Manual check with expected results](../powerbi/README.md#slicer-and-interaction-acceptance)

## E3 recovery and hardening — 2 December 2026

The current Desktop save is authoritative. All 89 project files were backed up and hash-verified in `artifacts/e3/backups/20261202T162055157394Z`. The two corrected DAX expressions, catalog, manual queries and runbook account for all four changed project files. All 55 PBIR definitions and the local caches match the backup. The generator now writes comparison copies outside the working project.

The existing PostgreSQL container started healthy. Read-only source/SQLite/PostgreSQL/dbt reconciliation passed, as did the row-level comparison of all six report inputs. Native TMDL, catalog, 55 current PBIR files, theme and 71 field projections passed. Pytest ran 75 cases: 72 passed, three opt-in PostgreSQL mutation cases skipped, zero failures or errors. The focused E3 suite passed all 13 cases.

**Next gate:** open `powerbi/EnterpriseIQ.pbip`, refresh in PostgreSQL mode, run the three acceptance queries, and exercise each page's slicers using the expected results in [the Desktop runbook](../powerbi/README.md#exact-manual-desktop-verification). Actual DAX results, rendering and interactions remain unverified. E3 remains uncommitted.

## E3 reserved-name compatibility fix — 7 November 2026

The user's manual Desktop opening exposed a real defect missed by earlier metadata-only checks: table `Measures` is reserved. Renamed it to `_Measures` in its TMDL declaration/partition/file, model table references, generator and 30 visual binding files. All 58 individual DAX definitions/names/formats, report layouts/theme, six relationships and manual unqualified DAX queries are preserved. The project was fully backed up and verified before migration at `artifacts/e3/backups/20261107T202330417448Z`.

Permanent case-insensitive reserved-name checks now run in the generator and both validation paths. Added a seven-case regression suite plus checks for duplicate names and stale references. Pre-fix reproduction: 6 passed / 1 failed; post-fix targeted: 7 passed; full suite: **66 passed, 3 skipped, 0 failures/errors in 13.36s**. Native TMDL/PBIR/theme checks passed. Preservation checks and a second regeneration verified identical valid non-cache assets, unchanged measures and only intended project reference changes. Exact files/results are in `reports/e3/compatibility_fix.json` and `compatibility_files_changed.txt`. E1/E2 business logic remains untouched; no GUI control, staging, commit or push occurred.

**Next step: manually reopen the fixed `powerbi/EnterpriseIQ.pbip`.** Close the old failed/in-memory copy without saving over the fixed files first. The specific reserved-name defect is removed; another successful opening, refresh, DAX execution and page rendering are still UNVERIFIED. Do not claim E3 completion until those manual checks pass. See the compatibility correction at the top of `12_E3_POWERBI_IMPLEMENTATION_AND_VERIFICATION.md`.

## E3 resumed without Desktop control — 7 November 2026

**Latest status: E3 authored / automated checks PASS; overall E3 UNVERIFIED pending manual Desktop verification.** E2 is committed at `0b14d7ff91f4c67143f2ea3eee16a40bc18de313`. E3 is uncommitted; nothing was staged/pushed/published. This resumed the existing `build_e3_powerbi.py`; it did not rebuild E1/E2 or use Computer Use, mouse/screen control, Desktop automation or a DAX execution engine.

Created complete timestamped SHA-256-verified recovery copies before authoring; the first original is `artifacts/e3/backups/20261107T195723392705Z`. Populated the genuine PBIP with ten table definitions, six many-to-one one-direction relationships, 58 DAX measures, three 1440×900 pages / 49 visual containers and a registered enterprise theme. PostgreSQL Import is default; an explicitly labeled CSV fallback remains a manual option. Added three manual DAX query files and exact Desktop steps in `powerbi/README.md`. The new implementation report is `12_E3_POWERBI_IMPLEMENTATION_AND_VERIFICATION.md`; the existing E2 semantic document is preserved.

Actual native Microsoft TOM deserialization passed (10 tables / 58 measures / 6 relationships). Official-schema validation passed all 55 PBIR JSON files and the theme, with field/measure references, dependency cycles, page links, bounds and tab-order checks. Safe repeated authoring produced byte-identical non-cache project assets. Source checks compared six E3 exports against actual PostgreSQL (588 sales lines, 60 customers, 2 products, 4 regions, 3 channels, 2 promotions); the five core KPI totals, dimension rollups and exact accounting bridge match E2. The existing E2 four-layer reconciliation was rerun read-only and passed. These checks do not execute Power BI measures.

Regression command: `.\.venv-e2\Scripts\python.exe -m pytest -q --junitxml=reports/e3/regression-tests.xml`: **59 passed, 3 skipped, 0 failed/errors in 43.48s**. The skipped tests are opt-in PostgreSQL mutation/reload integration cases; they were deliberately left off to preserve the verified raw/mart snapshot. Actual readonly PostgreSQL checks were executed separately. No E1/E2 implementation or test file changed.

Fixed script defects: native TMDL Date-property ordering, duplicate tab/z-order on repeat authoring, row-specific latest-month fallback, previous-period filtering, narrative bindings/font sizing, and nullable CSV promotion IDs. Corrected a transient Python dictionary syntax error before successful re-authoring. Parser/schema/source evidence and asset hashes are retained in `reports/e3/`; recovery copies and cached schemas are ignored under `artifacts/e3`. `.pbi`, ABF, PBIX and credentials remain ignored. No screenshots or Desktop success claims were fabricated.

**Next specific action is manual Desktop verification**, not E4: close the older in-memory report without saving over the authored files, reopen `powerbi/EnterpriseIQ.pbip`, review parameters, Refresh and supply local credentials yourself if asked, check row counts and relationships, run `powerbi/validation/01–03` queries, compare `reports/e3/source_reconciliation.json` / `expected_dimension_totals.csv`, and inspect all pages/slicers/navigation. Record genuine results afterward. E3 stays UNVERIFIED until opening, loading, DAX reconciliation and rendering/interaction checks pass. Full exact instructions and fallback limitations are in `powerbi/README.md`.

## E2 verified implementation — 7 November 2026

**Latest milestone status: E2 PASS. E3 is not started.** Baseline local commit remains `fb4b4846fb46ccf952f7d5b2fe0e0eb20e4aa7d1`; E2 files are uncommitted and nothing is staged/pushed/published. Detailed implementation, actual commands, issues and seven acceptance results are in `11_E2_IMPLEMENTATION_AND_VERIFICATION.md`; source-to-mart grains and ten business measures are in `12_E2_SEMANTIC_MODEL.md`.

Delivered a dedicated persistent localhost PostgreSQL Docker Compose service with health check and exact image digest, a separate `.venv-e2` with pinned/locked dependencies, a reusable validated PostgreSQL adapter with transactional replace and ingestion metadata, a separate E2 CLI and four-layer financial reconciliation, 28 real dbt models, 181 data tests, two financial unit tests, real reporting exports, semantic documentation, fault/repeatability verification and evidence capture. Added PostgreSQL DATE/BIGINT SQL while preserving E1's SQLite code and cohort definitions. Updated README, .gitignore and the source dictionary pointer. New files are under compose/env setup, dbt/, scripts/, src/enterpriseiq/, tests/test_e2.py, docs/11–12 and reports/e2/; full paths/hashes and actual results are retained in evidence. Runtime credentials, venvs, generated dbt folders and artifacts remain ignored.

Actual local PostgreSQL is **17.11**, not a substitute engine. Docker client 29.7.2 / Compose 5.3.1 were already installed. Engine startup initially failed, then succeeded after existing Desktop startup and user confirmation. No system package was installed. Approved downloads installed dbt Core 1.9.8, dbt-postgres 1.9.1 and psycopg 3.2.6 in the isolated environment. Sandboxed package-index/Docker/local TCP restrictions required approved external execution. Pip check passed and the generated lockfile was checked using pip's no-index dry-run.

Verification: original E1 suite **52 passed** (43.33s during Docker startup). Complete E1/E2 suite with real PostgreSQL **60 passed, 0 failed/errors/skipped in 16.20s**. Two subsequently added precision regressions passed separately (0 failures; 8 other E2 tests deselected). Future full collection includes those extra cases; do not retrospectively call the executed 60-test run a 62-test run. Final live dbt build: **211 successful results = 28 models + 181 data tests + 2 unit tests**, zero errors/warnings/skips. Actual dbt debug and documentation generation also succeeded. All current source Python / E1 SQLite / PostgreSQL raw / dbt core KPIs reconcile exactly, with strict rejection of fractional cents and six-decimal percentages.

Raw source snapshot remains **1,387 synthetic records across ten tables**. Sixteen marts include 588 completed sales lines, 294 completed orders, 364 captures, 49 returns and two monthly performance rows. January/February net revenue remains EUR 38,397.50 / 41,975.00; gross margin remains 38.318901% / 2.513401%. Four-layer JSON/Markdown reconciliation, current raw load metadata, actual mart counts/exports, JUnit, final dbt statuses, lineage and code hashes are retained under `reports/e2/` and `artifacts/e2/`.

Actual failure checks: rejected duplicate/missing-key/broken-FK inputs before connecting; preserved prior snapshot after rejected input; forced PostgreSQL CHECK failure rolled back TRUNCATE, inserts and metadata. Live dbt tests caught a one-cent capture mismatch, a one-cent KPI drift and a duplicate sales fact (one violating result each). All mutations were restored. Reconciliation rejected both KPI drift and stale marts after a raw reload. All sixteen mart business contents matched after identical reload/build, excluding deliberately variable load metadata; SHA-256 `3e458b72e2e46ee8c67e346e90ac4d1f3736d14a7bf78aa6bc3e3f8ca97be3e1`.

Resolved defects: sanitized a driver error path after test diagnostics exposed a local password; rotated that password, refreshed container config and redacted saved copies. Financial dbt unit fixtures required explicit numeric scale and complete SQL expected schemas; targeted and full builds subsequently passed. Corrected Windows UTF-8 diagnostic handling and preserved actual build results before dbt docs generation could overwrite runtime results. The first restricted integration run (56 pass / 3 connection failures) is a resolved environment failure, not the final outcome.

No unresolved E2 acceptance blocker. Remaining limitations: small synthetic retail scenario, local owner role/no production TLS/access design, single-writer full refresh, no migration framework, no production-scale/concurrency/recovery certification, no CI and no Power BI file. Database transactions do not atomically publish separate filesystem reports. Container is left healthy/running; cleanup commands are documented, destructive volume reset was not executed. Original E1 audit/implementation sections below are historical.

**Next E3 step:** connect Power BI to `e2_marts`, build a date dimension and single-direction dimension/fact relationships, implement the ten documented measures, and reconcile gross sales/net revenue/gross profit with the E2 baseline before building executive, region/channel and customer/product views. Do not mix event-date returns with cohort measures. Start E3 only when requested.

## Independent QA audit — 7 November 2026

Latest verdict: **READY FOR E2**; E2 has not started. This audit supersedes the initial 51-test evidence with **52 passed, 0 failed, 0 errors, 0 skipped in 8.72s**. Baseline rerun was 51 passed in 8.75s. A newly added regression first failed (1 failed in 0.58s), then passed in the full suite after the fix. Historical JUnit results remain explicitly labeled.

Reviewed the actual 40 original non-ignored files, including code, SQL, tests, dependency/configuration files, documents and evidence. Added a separate CSV arithmetic/artifact auditor and a final inventory of all commit candidates. No application placeholders or broken imports were found. Reproduced and fixed a P2 reporting defect: a CSV path pointing to a directory triggered a second read failure during source hashing and suppressed the rejection report. `sources.py` now permits unreadable hashes to be omitted only for invalid-batch reporting, `validation.py` uses that mode, and `tests/test_audit_regressions.py` proves a readable REJECTED report and no database. Valid-batch hashing remains strict.

Actual audit commands, outcomes and acceptance checklist: `docs/10_E1_INDEPENDENT_AUDIT.md`. Added `scripts/audit_e1.py`; refreshed evidence using `scripts/capture_evidence.py`. Current `pytest.xml` and `execution_summary.json` show 52 passing tests. Reexecuted `scripts/verify_e1.py --output artifacts/audit/verification`: 24/24 corrupted cases rejected. Its current summary was copied to the standard capture input and evidence. Detailed dirty outputs remain under that audit destination.

Independent CSV calculations, using no application metric functions, match all five KPIs exactly. Every SQLite row matches its source row; integrity/FK checks pass. Two post-fix CLI runs at `artifacts/audit/run_a` and `run_b` generated 17 byte-identical files, including SQLite. Dataset remains 1,387 synthetic records across ten tables; KPI values are unchanged. Standalone generate/ingest and the installed console entry point also work on Windows/Python 3.12.0; pip check passes.

Git index remains empty. Ignore checks cover venv, generated artifacts, caches, SQLite and .env paths. Candidate-file inspection found no recognizable private-key/OpenAI/GitHub token strings or observed credentials. Recommended first-commit paths are in `reports/evidence/first-commit-files.txt`; nothing was staged, committed, pushed or published. Remaining unverified areas include new-machine installation during this audit, other platforms, production scale/concurrency/recovery, CI and later-milestone integrations. The existing venv was reused rather than rebuilt.

The detailed initial implementation record below is preserved as history.

**Session date:** 7 November 2026 (Europe/Berlin). **Milestone:** E1 complete, verified locally. **Next:** E2, not started. The historical master continuity and build brief are preserved without modification.

## Starting state and decisions

The workspace initially contained only `docs/00_MASTER_CONTINUITY.md` and `docs/01_ENTERPRISEIQ_BUILD_BRIEF.md`. There was no implementation, Git repository, virtual environment or generated dataset. No applicable AGENTS.md was found in the workspace/ancestor locations inspected.

Python resolved to the installed Python 3.12.0 interpreter; Git reported 2.56.0.windows.4. `py -0p` reported no registered interpreters, but `python` worked, so all instructions use `python` and the explicit virtual-environment executable. Git was initialized on branch `main`; no commit, remote, push or CI run was created.

Implementation decisions:

1. Use standard-library Python + SQLite for an offline E1 runtime. Install only pinned test/build tooling in `.venv`.
2. Generate one explicitly synthetic commercial dataset rather than download an unreviewed public dataset.
3. Keep integer EUR cents, per-unit half-up tax/discount rounding, and Decimal percentages.
4. Reject an entire invalid batch; preserve the previous valid database. Do not silently delete invalid rows and publish incomplete totals.
5. Model historical costs, promotions, multiple captures and multiple partial returns explicitly.
6. Use order-cohort economics with observed refunds through a fixed cutoff. Reverse COGS only for restocked units.
7. Reconcile independent source Python calculations with SQL on every successful ingestion.
8. Keep PostgreSQL, dbt and Power BI as planned capabilities; do not implement E2–E5 prematurely.

## Changed/created files

| Area | Files |
|---|---|
| Project/environment | `.gitignore`, `pyproject.toml`, `requirements-dev.txt`, `README.md`, local `.venv/`, local `.git/` |
| Configuration/source provenance | `config/e1.toml`, `data/README.md` |
| Python package | `src/enterpriseiq/__init__.py`, `__main__.py`, `cli.py`, `contracts.py`, `sources.py`, `validation.py`, `metrics.py`, `pipeline.py` |
| Database/metric SQL | `src/enterpriseiq/sql/schema.sql`, `src/enterpriseiq/sql/kpis.sql` |
| Tests | `tests/conftest.py`, `tests/test_pipeline.py`, `tests/fixtures/corruptions.json` |
| Reproducible verification | `scripts/verify_e1.py`, `scripts/capture_evidence.py` |
| New documentation | Documents 02–09, including this tracker; original documents 00/01 untouched |
| Compact actual evidence | `reports/evidence/pytest.xml`, `data_quality.json`, `data_quality.md`, `kpis.json`, `kpis.md`, `run_manifest.json`, `verification.json`, `execution_summary.json`, `README.md` |
| Generated, Git-ignored outputs | `artifacts/e1/`, `artifacts/verification/`, `artifacts/manual/`, `artifacts/manual-rejection/` |

## Actual commands and outcomes

These commands were executed in the project root. Setup/install commands were rerun where described below; the final successful state is recorded. Read-only inspection also used `Get-Content`, `Get-ChildItem`, `rg --files`, `Get-Command python` and `Get-FileHash`.

```powershell
python --version
py -0p
git --version
python -m pip --version
git status --short
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .
.\.venv\Scripts\python.exe -m enterpriseiq run --output artifacts/e1
.\.venv\Scripts\python.exe -m pytest -q --junitxml=reports/evidence/pytest.xml
.\.venv\Scripts\python.exe scripts/verify_e1.py --output artifacts/verification
git init -b main
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pip freeze
Get-FileHash -Algorithm SHA256 docs/00_MASTER_CONTINUITY.md,docs/01_ENTERPRISEIQ_BUILD_BRIEF.md
.\.venv\Scripts\python.exe -m enterpriseiq generate --output artifacts/manual
.\.venv\Scripts\python.exe -m enterpriseiq ingest --source artifacts/manual/source --output artifacts/manual
.\.venv\Scripts\python.exe -m enterpriseiq ingest --source artifacts/verification/dirty/duplicate_order/source --output artifacts/manual-rejection
Write-Output "Expected rejection exit code: $LASTEXITCODE"
.\.venv\Scripts\python.exe scripts/capture_evidence.py
git status --short
```

Environment problems and fixes:

- Initial `git status` reported “not a git repository”, consistent with the empty starting state; initialized `main` after implementation.
- Sandboxed dependency installation could not resolve the package index. Retried with the required approved network escalation; pinned dependencies installed successfully.
- The first editable-package build failed because setuptools interpreted braces in the sandbox temporary path as a variable. Retried the same local install outside the sandbox with approval; it succeeded. Before that successful install, an attempted pipeline/test invocation failed with `No module named enterpriseiq` / a conftest import error. No test cases ran in that failed attempt. After installation, both commands succeeded.
- No application-code assertion failures occurred in the completed pytest run. The suite reported **51 passed in 15.32 seconds**, zero failed, zero errors and zero skipped. This is an observed test duration, not a performance SLA.
- `pip check` reported **No broken requirements found**. No system-wide package installation, Docker or cloud installation was performed.

## Verified results

- Pipeline: **PASS**. Loaded 1,387 validated synthetic records across ten tables, with zero quality issues.
- SQLite integrity and foreign-key checks: **PASS**.
- All source/SQL monetary totals and quantities reconcile exactly; percentage outputs also match: **PASS**.
- Two independent runs: identical source hashes, logical database hash, quality reports, manifests and KPI reports: **PASS**.
- Deliberately corrupted extracts: **24/24** rejected with expected issue codes. Manual duplicated-order ingestion also exited **2** with an actual readable report.
- Previous database preservation after invalid input: **PASS**, tested byte-for-byte.
- Independent `generate` then `ingest` command path: **PASS**, 1,387 records loaded.
- Initial synthetic business scenario: January/February net revenue **EUR 38,397.50 / EUR 41,975.00**; gross margin **38.318901% / 2.513401%**.

Canonical logical database SHA-256:
`569cc22731fa461c65d1c3334d1b87bc258e546090a1e222d85fb9310fd78f9e`.

Original document SHA-256 values (files were not edited):

- `00_MASTER_CONTINUITY.md`: `ab28727313349bab795c85ba426860fa515a829d79a52ea9739261abbbda7861`
- `01_ENTERPRISEIQ_BUILD_BRIEF.md`: `06dbecaa2dd21b576da5fc079f7feff33f40082eff37350f1b4655ca44bd647b`

Evidence timestamps are actual UTC values in JSON; this session's user-facing date uses Europe/Berlin. Implementation hashes and exact test counts are in `reports/evidence/execution_summary.json`. No commit hash exists yet; file hashes provide the execution snapshot linkage.

## Limitations and next actions

E1 is complete, with no blocked E1 acceptance requirement. Production-scale throughput, concurrent writers, incremental loading, transactional publication of all report files together, production security and recovery are **UNVERIFIED**. The database alone is atomically replaced. A failed validation updates the latest quality report while older database/KPI files remain last-successful artifacts; always inspect status and use distinct run folders when retaining history.

The scenario is synthetic, small, EUR-only, and uses simplified tax/shipping and inventory assumptions. Full financial accounting, causal attribution, recommendations, real-world impact, other industries, public data, CI and deployment are not implemented. Only Windows/Python 3.12.0 has been executed. The Git repository is initialized but uncommitted and has no remote.

**Precise E2 handoff:** build a trusted analytics model using these existing fixed-seed sources and metric contracts. First provision an explicitly chosen PostgreSQL environment; map dates to DATE and cents to BIGINT. Add dbt raw/staging and separate order-line, payment and return facts with conformed customer/product/date/region/channel dimensions. Add model uniqueness, relationship and grain tests. Reconcile gross sales, net revenue, COGS, gross profit and margin exactly against this E1 baseline, including split payments, multiple partial returns and cancellation fixtures. Do not add Power BI until the E2 reconciliation gate passes; Power BI belongs to E3. Do not claim PostgreSQL or dbt working before actual execution.
