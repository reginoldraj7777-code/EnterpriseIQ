# Actual E2 verification evidence — SYNTHETIC

Evidence files here come from executed commands; generated source extracts, database data, full dbt runtime files and exports remain under ignored runtime directories.

| File | Meaning |
|---|---|
| e1-baseline.xml | Original 52-test E1 regression run before E2 changes |
| pytest.xml | Complete E1/E2 suite against actual PostgreSQL, with integration enabled |
| precision-tests.xml | Two later targeted regressions for fractional/non-finite cents (when not yet included in the full suite) |
| postgres_load.json | Current PostgreSQL load ID, config, source hashes, counts and server version |
| reconciliation.json / .md | Source Python, E1 SQLite, PostgreSQL and dbt five-KPI comparison |
| dbt_results.json | Compact actual final build results, including every model and test status |
| model_lineage.json | Actual model dependencies from generated dbt manifest |
| failure_and_repeatability.json | Deliberate failure detection and repeated business-content hash |
| execution_summary.json | Actual environment, counts, mart sizes and implementation hashes |

Reproduce with README E2 commands, run `scripts/verify_e2.py` against the default approved E1 scenario, and then `scripts/capture_e2_evidence.py`. The verification script intentionally creates three temporary data faults and restores each; its expected failing tests are distinct from the final successful build. It also proves that reconciliation rejects old marts after raw reload.

Full real logs are `artifacts/e2/dbt_debug.log`, `artifacts/e2/repeat/dbt_build.log`, and `artifacts/e2/faults/*/dbt_test.log`. dbt docs are in `dbt/target/index.html` and `catalog.json`. PostgreSQL loading and business arithmetic are not simulated. Local credentials are excluded and scanned out of retained evidence. No Power BI, cloud deployment or production-scale claim is made.
