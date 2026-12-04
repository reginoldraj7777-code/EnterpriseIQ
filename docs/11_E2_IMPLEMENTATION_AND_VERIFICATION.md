# EnterpriseIQ E2 — implementation and verification

Session: 7 November 2026 (Europe/Berlin). Baseline commit: `fb4b4846fb46ccf952f7d5b2fe0e0eb20e4aa7d1`. E1 source generation, validation, SQLite loading and financial definitions are preserved. E2 changes are uncommitted; no push/publication was performed.

## Implemented files and boundaries

| Files | Actual implementation |
|---|---|
| compose.yaml, .env.example, scripts/e2-env.ps1 | Localhost-only PostgreSQL service, pinned image digest, persistent volume, health check, locally generated ignored password |
| requirements-e2.txt / requirements-e2-lock.txt | Pinned top-level E2 dependencies and actual resolved Windows dependency snapshot; separate .venv-e2 |
| src/enterpriseiq/postgres.py | Reusable E1-validated PostgreSQL snapshot adapter with native dates, integer cents, transactional reset, counts and metadata |
| src/enterpriseiq/e2.py | Separate E2 CLI; actual dbt subprocesses and four-layer reconciliation |
| src/enterpriseiq/sql/postgres_schema.sql / postgres_kpis.sql | PostgreSQL schema/constraints and executable E1-equivalent raw KPI SQL |
| dbt/dbt_project.yml / profiles.yml | Environment-based dbt Core/PostgreSQL project and isolated schemas |
| dbt/models/staging/*.sql + schema.yml, models/sources.yml | Ten typed source-preserving staging models; source contracts and tests |
| dbt/models/intermediate/*.sql | Return aggregation and completed-order line calculations |
| dbt/models/marts/*.sql + schema.yml + unit_tests.yml | Six dimensions, four separate facts, six commercial summaries and financial unit tests |
| dbt/macros/*.sql, dbt/tests/*.sql | Shared business aggregations, composite-grain test, seven custom quality/reconciliation tests |
| tests/test_e2.py | Rejection before connection, snapshot mismatch, safe errors, actual reload/rollback/dirty preservation |
| scripts/verify_e2.py / capture_e2_evidence.py | Controlled fault injection/restoration, repeated mart comparison, real evidence and CSV export |
| README.md, docs/04_DATA_DICTIONARY.md, docs/05_EXECUTION_TRACKER_AND_HANDOFF.md, docs/12_E2_SEMANTIC_MODEL.md, dbt/README.md, reports/e2/README.md, .gitignore | Setup, current state, definitions, lineage, evidence guide and runtime exclusions |

The complete model names/grains and preliminary ten-measure contract are in `12_E2_SEMANTIC_MODEL.md`. Every model has a declared grain. No forecasting, AI, UI, Power BI visualizations or `.pbix` was introduced.

## Environment and actual commands

Docker client 29.7.2 and Compose v5.3.1 were already installed. Docker Desktop initially had no usable Linux engine; starting the existing installation and the user's confirmation resolved startup. No Docker Desktop, PostgreSQL system package, paid service or unrelated software was installed. PostgreSQL runs in the project Docker service, **17.11**, on native PostgreSQL tables; SQLite is used solely as the unchanged E1 comparison baseline.

Actual image: `postgres@sha256:ff87138949ad9a46f32ff23bd6852b52ce024a13dffe9b4087be98292cdd3b4f`, pinned in Compose. Default host is 127.0.0.1, host port 55432, container port 5432. Data survive service/container replacement in the named volume. Python 3.12.0, dbt Core 1.9.8, dbt-postgres 1.9.1 and psycopg 3.2.6 were installed and used. The full resolved dependency snapshot is retained; pip check passed.

Primary commands actually executed from the project root (retries described below):

```powershell
git status --short
git log -1 --oneline
docker version
docker compose version
docker info --format '{{.ServerVersion}}'
wsl --status
docker desktop start
python -m venv .venv-e2
.\.venv-e2\Scripts\python.exe -m pip install -r requirements-e2.txt
.\.venv-e2\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .
. .\scripts\e2-env.ps1
docker compose up -d --wait
.\.venv\Scripts\python.exe -m pytest -q --junitxml=reports/e2/e1-baseline.xml
.\.venv-e2\Scripts\dbt.exe parse --project-dir dbt --profiles-dir dbt
.\.venv-e2\Scripts\python.exe -m pip check
.\.venv-e2\Scripts\python.exe -m pip freeze --exclude-editable
.\.venv-e2\Scripts\python.exe -m enterpriseiq.e2 run
$env:E2_POSTGRES_TESTS='1'
.\.venv-e2\Scripts\python.exe -m pytest -q --junitxml=reports/e2/pytest.xml
.\.venv-e2\Scripts\python.exe -m enterpriseiq.e2 run
.\.venv-e2\Scripts\python.exe scripts/verify_e2.py
.\.venv-e2\Scripts\python.exe scripts/capture_e2_evidence.py
git check-ignore .env.e2 .venv-e2/ dbt/target/ dbt/logs/ artifacts/e2/
```

The `run` command executes actual `dbt debug`, `dbt build` and `dbt docs generate` with explicit project/profile directories, writing their logs under `artifacts/e2`. The verification script also runs targeted `dbt test --select payment_reconciliation`, `kpi_drift` and `unique_fct_sales_order_item_id`, then a complete build/docs/reconciliation after restoring faults and reloading sources. A separate targeted build for `monthly_commercial_performance` verified both financial unit fixtures. A direct build selection `test_type:unit` selected no tasks; this was not counted as test execution.

The README provides exact repeatable Windows setup/run and nondestructive stop/down instructions. Cleanup/reset commands are documented but destructive volume removal was not executed. The E2 container is left running with its persistent data for inspection. The local Compose role is the bootstrap owner in an isolated demo; production least-privilege roles, TLS and access governance remain unimplemented.

## Financial and source reconciliation

The executed comparison validates the source records, matches the SQLite baseline record-for-record against the input, compares source Python/SQLite/PostgreSQL/dbt monthly KPIs, checks raw counts and source hashes/configuration, and rejects a mart load ID that differs from the current raw load. Monetary tolerance is **zero cents**; gross margin uses six percentage decimals, matching E1 half-up rounding. No production transformation contains expected benchmark totals.

| SYNTHETIC EUR | January 2026 | February 2026 |
|---|---:|---:|
| Gross sales | 39,400.00 | 50,450.00 |
| Net revenue | 38,397.50 | 41,975.00 |
| COGS | 23,684.00 | 40,920.00 |
| Gross profit | 14,713.50 | 1,055.00 |
| Gross margin | 38.318901% | 2.513401% |

All periods use original order month with refunds observed through 15 March 2026. Tax/shipping remain excluded; cancelled orders remain excluded; only restocked units reverse original cost. Return/capture facts remain separate, preventing revenue multiplication. New measures define distinct completed orders, net-revenue AOV and unit-based return rate, with explicit zero-denominator behavior.

Expected raw snapshot size remains **1,387 synthetic records**: regions 4; channels 3; customers 60; products 2; product_costs 4; promotions 2; orders 300; order_items 599; payments 364; returns 49. Actual counts and every mart's size are captured from PostgreSQL in the evidence summary; ingestion history is additional processing metadata, not extra commercial source records.

## Executed tests, issues and fixes

Original E1 baseline: **52 passed, 0 failed/skipped**, actual duration 43.33s during Docker startup. Complete E1/E2 suite with real PostgreSQL access: **60 passed, 0 failed, 0 errors, 0 skipped in 16.20s**. Tests demonstrate repeated raw loads, native DATE/BIGINT types, invalid batches never connecting, prior data surviving a rejected batch, and rollback of both TRUNCATE and metadata after a deliberately forced PostgreSQL CHECK failure.

The initial successful live build ran 28 models and 181 data tests (209 successful results). Two additional dbt unit tests cover distinct-order/ratio aggregation and full-refund zero revenue with retained loss. Current final build/test counts, repeatability status and complete outcomes are recorded in `reports/e2/dbt_results.json` and `execution_summary.json`; no parse-only check is treated as execution.

Issues resolved:

- Sandboxed package-index access failed; approved installation into the isolated venv succeeded. Local Docker/localhost TCP calls also required permitted execution outside the sandbox. An initial restricted test attempt had 56 passing and 3 failing connection tests; actual unrestricted PostgreSQL tests then passed completely.
- A driver traceback included a local password in failed test diagnostics. The password was rotated in PostgreSQL and ignored local configuration, saved diagnostic copies were redacted, and the container configuration refreshed. The connection wrapper now suppresses driver traceback chains and pytest-local exposure, raising a sanitized error. A regression test verifies credential-bearing driver messages cannot appear in formatted errors. Final evidence is scanned for the current password before capture.
- Financial dbt unit expectations initially differed by numeric scale; SQL-format expected fixtures then needed the full output column schema. Both fixtures were corrected using explicit NUMERIC values and all output columns. Targeted monthly execution then passed both unit tests and its model/data checks. Business transformations and E1 financial definitions did not change.
- Windows code-page handling produced diagnostic Unicode errors when showing unit-test differences; dbt child output is now UTF-8 and console rendering safely escapes unsupported characters while retaining UTF-8 logs.
- Reconciliation was hardened to reject fractional-cent or non-finite monetary values rather than silently converting them to integers. Two additional targeted precision regressions passed (0 failed, 8 deselected); the complete 60-test run above predates these added cases. Current source/SQLite/PostgreSQL/dbt reconciliation also passed with the strict normalizer.
- dbt documentation generation replaced its runtime `run_results.json`, which could hide unit-test outcomes during evidence capture. Successful builds now immediately preserve `dbt_build_results.json`; capture reads that actual build snapshot rather than documentation-generation results. A full final build was executed to retain all 211 model/test outcomes.

Controlled fault tests verify a one-cent payment mismatch, a one-cent monthly KPI drift and a duplicate sales fact cause their intended dbt tests to fail with actual violating rows. Each mutation is restored in a finally block. Reconciliation also rejects a one-cent KPI drift and old marts after raw refresh. Repeatability compares business contents of all sixteen marts while excluding nondeterministic load IDs; generated IDs/timestamps intentionally change between runs.

## Evidence, acceptance and next step

Actual outputs are in `reports/e2/`: original E1 and combined JUnit, reconciliation JSON/Markdown, dbt outcomes, model lineage, controlled failures/repeated content hashes, and execution summary. Generated interactive dbt docs and catalogs are in `dbt/target/`; actual reporting datasets and CSV exports are in PostgreSQL `e2_marts` and `artifacts/e2/exports`. Runtime files, credentials and both virtual environments are ignored. No files were staged or committed for E2.

Acceptance is finalized from actual execution below; later release features are not counted as implemented. Remaining limitations are a small synthetic retail fixture, local single-writer full refresh, no production migration/versioning framework or production role/TLS policy, no scheduled orchestration, no multi-file publication transaction and no concurrency/scale certification. A new machine installation and other OS/Python versions are unverified. The default-scenario fault harness is a demo verification tool, not a production data-repair utility.

| E2 acceptance criterion | Result | Evidence |
|---|---|---|
| Actual PostgreSQL loading works | PASS | PostgreSQL 17.11; ten tables / 1,387 rows; rollback and repeat-load checks |
| dbt executes against PostgreSQL | PASS | Actual debug/build/docs; 28 models + 181 data tests + 2 unit tests; 211 successful build outcomes |
| Model grains and relationships validated | PASS | PK, null, relationship, composite grain, fact-count and lineage tests |
| E1 regression suite preserved | PASS | Original 52 pass; included in the complete 60-test PostgreSQL run |
| Five core KPIs reconcile | PASS | Exact cents and six-decimal margin across source Python, SQLite, PG raw SQL and dbt |
| New quality tests demonstrate failure handling | PASS | Invalid-input rejection, transactional rollback, three intended dbt failures, stale-mart rejection, precision regressions |
| Windows instructions and evidence complete | PASS | Fresh isolated Windows/Python 3.12 environment; actual setup/run evidence, docs, lockfile and exports |

Final result: **E2 PASS**. No unresolved E2 acceptance blocker. The final full build has zero errors/warnings/skips; intentional fault runs are separately labeled. Sixteen physical marts include 588 sales lines, 294 completed orders, 364 captures, 49 refunded returns, two monthly rows and business summaries. All sixteen marts have matching business-content SHA-256 across reload/build: `3e458b72e2e46ee8c67e346e90ac4d1f3736d14a7bf78aa6bc3e3f8ca97be3e1`. Load IDs and processing timestamps deliberately change.

For E3, use the verified PostgreSQL `e2_marts` datasets, create the date dimension and Power BI relationships, implement the ten measure contracts from `12_E2_SEMANTIC_MODEL.md`, and prove at least gross sales, net revenue and gross profit agree with the E2 reconciliation before designing the executive, regional/channel and customer/product report pages. No `.pbix` exists yet.
