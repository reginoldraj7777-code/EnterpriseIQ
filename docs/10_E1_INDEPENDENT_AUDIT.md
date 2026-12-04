# E1 independent quality audit — 7 November 2026

Verdict: **READY FOR E2**. This audit implements no E2 functionality and performs no staging, commit, push or publication.

## Scope and evidence

The premise of exactly 30 files did not match the workspace: the original delivery contained 40 non-ignored files including the preserved planning documents and generated evidence. The audit inspected the actual code, SQL, configuration, test fixtures, dependency files, documentation and reports, rather than stopping at 30. The final self-excluding inventory with sizes and SHA-256 hashes is in `reports/evidence/audit-results.json`. Python/SQL review found no unfinished application stubs, broken imports or fake integrations. JSON and XML evidence were parsed; documentation was checked against the build brief and expanded E1 acceptance criteria.

## Executed commands and results

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pytest -q --junitxml=reports/evidence/audit-pytest.xml
.\.venv\Scripts\python.exe -m enterpriseiq run --output artifacts/audit/run_a
.\.venv\Scripts\python.exe -m enterpriseiq run --output artifacts/audit/run_b
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest tests/test_audit_regressions.py -q --junitxml=reports/evidence/audit-before-fix.xml
# After fixing the reproduced defect:
.\.venv\Scripts\python.exe -m pytest -q --junitxml=reports/evidence/audit-pytest.xml
.\.venv\Scripts\python.exe -m enterpriseiq run --output artifacts/e1
.\.venv\Scripts\python.exe scripts/verify_e1.py --output artifacts/audit/verification
.\.venv\Scripts\python.exe -m enterpriseiq run --output artifacts/audit/run_a
.\.venv\Scripts\python.exe -m enterpriseiq run --output artifacts/audit/run_b
.\.venv\Scripts\python.exe scripts/audit_e1.py
.\.venv\Scripts\enterpriseiq.exe --help
.\.venv\Scripts\python.exe -m enterpriseiq generate --output artifacts/audit/manual
.\.venv\Scripts\python.exe -m enterpriseiq ingest --source artifacts/audit/manual/source --output artifacts/audit/manual
.\.venv\Scripts\python.exe scripts/capture_evidence.py
git status --short
git ls-files --stage
git diff --cached --stat
git check-ignore -v .venv/ artifacts/ .env example.sqlite
```

The baseline full suite passed **51/51 in 8.75s**. The newly added regression first failed **1/1 in 0.58s**, proving the defect. After fixing it, the full suite passed **52 tests in 8.72s: 0 failures, 0 errors, 0 skipped**. JUnit files retain both the reproduced failure and final passing result, with clear labels. Original implementation-session results remain historical; current `pytest.xml` and execution summary now contain the audited 52-test result. The latest actual 24-case verification summary was copied into the standard evidence capture input, and evidence was refreshed.

## Defect found and fixed

**P2 — unreadable source path prevented rejection reporting.** If a required CSV path was a directory, validation correctly recorded `source_read`, but the quality-report hash collection tried to read it again and raised PermissionError on Windows. No database was loaded, but the required readable rejection report was absent. The regression proves the original failure.

Fixed `sources.source_hashes` to permit omission of unreadable file hashes **only when explicitly requested for a rejected batch**. `validation.write_quality_report` requests that mode when validation has failed. Successful generation/ingestion still uses strict hashing. Added `tests/test_audit_regressions.py` to assert DataRejected, a real REJECTED report with source_read, omission of the unreadable hash, and no database. No unresolved critical financial or data-integrity defect was found within the exercised E1 scope.

## Independent calculations and actual data

The audit script imports no EnterpriseIQ metric functions. It reads CSVs, loops through completed order lines and matching return events, verifies refund arithmetic and cumulative return quantities, reverses original cost only for restocked units, and calculates ratios using Decimal. It compares every resulting KPI against the published JSON, and every database record against the corresponding CSV record. SQLite integrity/FK checks also pass.

| SYNTHETIC EUR | January 2026 | February 2026 |
|---|---:|---:|
| Gross sales | 39,400.00 | 50,450.00 |
| Discounts | 657.50 | 5,842.50 |
| Merchandise refunds | 345.00 | 2,632.50 |
| Net revenue | 38,397.50 | 41,975.00 |
| COGS | 23,684.00 | 40,920.00 |
| Gross profit | 14,713.50 | 1,055.00 |
| Gross margin | 38.318901% | 2.513401% |

Formula checks: gross sales = sum(quantity × price); revenue = gross sales − discounts − merchandise refunds; COGS = sold original cost − restocked original cost; profit = revenue − COGS; margin = 100 × profit / revenue, undefined at zero revenue. Cancelled orders are excluded; taxes and shipping do not enter merchandise KPIs. Returns are attributed to original order month through the fixed observation cutoff. Payment captures are reconciled separately and never multiply sales totals.

Actual counts total **1,387 records**: regions 4; channels 3; customers 60; products 2; product_costs 4; promotions 2; orders 300; order_items 599; payments 364; returns 49. All database records match source records.

## Corruption and repeatability proof

The audit reexecuted all 24 corruption scenarios: **24/24 rejected**, with zero accepted rows and no database for each rejected destination. Examples:

| Injected corruption | Observed rule |
|---|---|
| Duplicate order identifier | duplicate |
| Blank customer key | missing |
| Missing product parent | foreign_key |
| Negative quantity | type_or_value |
| Captured amount set to one cent | payment_reconciliation |
| Excess returned quantity | return_quantity and refund_reconciliation |

Detailed current reports are under `artifacts/audit/verification/dirty/`. The summary is copied to `reports/evidence/verification.json`.

Two independent post-fix CLI runs used the same default configuration/seed. **All 17 output files matched byte-for-byte**, including all CSVs, source manifest, SQLite database, quality reports, KPI reports and run manifest. Byte-identical SQLite is an observation for this environment; portable reproducibility relies on the recorded logical content hash.

## Acceptance and limits

| Gate | Result |
|---|---|
| Business requirements, architecture, source/license and dictionaries | PASS |
| Documented CLI generation/ingestion and real database/reports | PASS |
| Required fields, keys, relationships, values and financial rules | PASS |
| Independent five-KPI arithmetic and return/cancellation treatment | PASS |
| Corrupted data rejected; previous valid database preserved | PASS |
| Fixed seed/configuration reproducibility | PASS |
| Complete automated suite | PASS — 52 passing |
| Windows Python 3.12 and documented CLI/options | PASS — Python 3.12.0, installed console/module entry points |
| Git ignore and staging hygiene | PASS — index empty, generated/runtime paths ignored |
| New cold-machine/clean-venv installation during this audit | UNVERIFIED — prior session installed successfully; audit reused that environment |
| PostgreSQL/dbt, Power BI reconciliation, investigation, forecasts, CI | UNVERIFIED — later milestone capabilities |
| Production scale, concurrent writes and multi-file publication recovery | UNVERIFIED |

README commands match the implemented options and installed tooling; module run, standalone generate/ingest, console help and pip dependency checks were executed in this audit. The venv and system tools were reused; no unnecessary rebuild or package download was done. The synthetic two-product dataset and simplified tax, shipping, refund and inventory assumptions remain explicit. Database replacement is atomic but separate report files are not one transaction. A rejected refresh retains old successful database/KPI outputs; inspect status.

Git index has no entries; nothing can be accidentally staged at this point. Candidate-file scan found no recognizable private-key/OpenAI/GitHub token patterns, and no actual credentials were observed during review; this is a bounded scan, not an exhaustive secret-detection certification. `.env`, venv, caches, SQLite and generated artifacts are ignored. No large generated files are recommended for the initial commit.

## First commit recommendation

Include exactly the relative file paths in `reports/evidence/first-commit-files.txt`: project/dependency/config files, data provenance, docs 00–10, Python/SQL implementation, tests/fixtures, three scripts, and compact labeled evidence. Retain the historical failing regression XML as proof of the fix, clearly distinguished from the final passing suite. Exclude `.venv/`, `artifacts/`, caches, egg-info, databases and any `.env` files. The manifest is a recommendation only; no staging or commit was performed. E2 may start after this audited E1 baseline is committed locally, when requested.
