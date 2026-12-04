# E1 testing and verification

Run the Windows setup in the root README before testing. Tests do not need the demonstration database, downloaded datasets or credentials. Every test creates independent temporary sources and databases. The CLI smoke test launches the installed package in a subprocess.

```powershell
.\.venv\Scripts\python.exe -m pytest -q --junitxml=reports/evidence/pytest.xml
.\.venv\Scripts\python.exe scripts/verify_e1.py --output artifacts/verification
```

## Coverage

| Area | Executed checks |
|---|---|
| Valid ingestion | Ten populated tables, SQLite integrity/FKs, exact SQL/source totals, scenario direction |
| Dirty business records | 24 named mutations in `tests/fixtures/corruptions.json`, expected code, zero accepted rows, no new database |
| Malformed sources | Missing/extra columns, duplicate headers, too few/many values, missing file, empty core table, invalid encoding |
| Refresh safety | A rejected source leaves the previous database byte-for-byte unchanged |
| Financial definitions | Hand-calculated result, split captures, cancelled lines, cross-month return, non-restock loss, multiple returns, cumulative limits, zero-revenue margin |
| Reproducibility | Two independent outputs have identical CSV hashes, manifests, quality and KPI reports; another seed changes data |
| Rounding/config | Half-up boundaries, undefined margin and rejected unsupported config values |
| CLI | Successful run exit 0; rejected data exit 2 and actionable error |

The financial fixture is independent of the stochastic generator. It is intentionally small enough to calculate by hand. SQL and Python use separate aggregation implementations; both are checked against the expected fixture. No test simply assumes a generated large total is correct because the same generator produced it.

The dirty-fixture JSON specifies exact repeatable mutations of otherwise valid seeded records. The verification script materializes each resulting **corrupted CSV extract** in `artifacts/verification/dirty/<name>/source/` and stores its real findings next to it. Rejected-fixture error logs during this script are expected. The summary is `artifacts/verification/verification.json`.

## Demonstrate one rejection manually

After verification has produced the deliberately duplicated order fixture:

```powershell
.\.venv\Scripts\python.exe -m enterpriseiq ingest --source artifacts/verification/dirty/duplicate_order/source --output artifacts/manual-rejection
$LASTEXITCODE
Get-Content artifacts/manual-rejection/data_quality.md
```

Expected exit code is 2, and the report includes `duplicate` with a CSV record reference. The verification summary also demonstrates missing mandatory keys, broken foreign keys, invalid numbers/dates, incorrect taxes, under-captured payments and over-refunds. Full-batch rejection is the accepted E1 policy; it is not selective repair or imputation.

## Evidence handling

`reports/evidence/pytest.xml` is actual JUnit output, including counts, timings and testcase names. Compact copies of the actual quality/KPI/manifest/verification JSON and readable reports accompany it. `scripts/capture_evidence.py` copies these outputs, checks successful statuses, records environment and preserved-document hashes, and hashes implementation files for traceability. Regenerate evidence after changing implementation; do not edit numeric evidence manually.

Evidence is local and verified on Windows/Python 3.12.0. CI, Linux/macOS execution, performance/scale benchmarks, PostgreSQL/dbt/Power BI tests, production recovery and adversarial security review are unverified/out of E1 scope. Git initialization does not imply a remote, commit or CI run exists.
