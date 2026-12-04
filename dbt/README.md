# EnterpriseIQ dbt project

All data are synthetic. See `../docs/12_E2_SEMANTIC_MODEL.md` for grains, relationships, lineage and ten measure definitions.

From the repository root in Windows PowerShell after the E2 environment and PostgreSQL are ready:

```powershell
. .\scripts\e2-env.ps1
.\.venv-e2\Scripts\dbt.exe debug --project-dir dbt --profiles-dir dbt
.\.venv-e2\Scripts\dbt.exe build --project-dir dbt --profiles-dir dbt
.\.venv-e2\Scripts\dbt.exe docs generate --project-dir dbt --profiles-dir dbt
```

The profile reads credentials exclusively from environment variables, using dbt's secret-prefixed password variable. Sources are in `e2_raw`. The profile's `e2` schema prefix and per-layer custom schemas produce `e2_staging`, `e2_intermediate`, and `e2_marts` using dbt's default schema naming behavior. No external dbt packages are required.

`sources.yml` and the staging/mart schema files use JSON syntax, a valid subset of YAML. Ten typed staging views preserve all records; two intermediate views calculate line-safe return/cost semantics; sixteen mart tables provide dimensions, separate facts and business summaries. Singular SQL tests enforce monetary rules, refund/payment consistency, counts, grain/lineage, independent raw-to-mart KPIs and summary rollups. Two unit tests cover distinct-order aggregation, ratio-of-totals, zero revenue and retained losses. Percentages are rounded to six decimals and remain NULL when their denominator is zero.

`dbt docs generate` produces the actual interactive documentation, manifest and catalog under ignored `dbt/target`. `logs/`, `target/` and dependency/runtime folders are not release source. Compact actual results are captured under `../reports/e2/` by the evidence script. A successful parse is not proof of execution; only live build/reconciliation results establish that.
