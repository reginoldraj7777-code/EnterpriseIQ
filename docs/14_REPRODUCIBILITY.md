# Reproduce EnterpriseIQ

## Start with an empty checkout

Use Python 3.12 and run these commands from the repository root in PowerShell. Install Docker with the Linux engine for the full check. Python package and container-image downloads need network access on first use. E1 and the archived forecast run locally after installation. Keep one reporting/build process per checkout.

```powershell
py -3.12 -m venv .venv-e2
.\.venv-e2\Scripts\python.exe -m pip install -r requirements-e2-lock.txt
.\.venv-e2\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .
.\.venv-e2\Scripts\python.exe -m pip check
.\.venv-e2\Scripts\python.exe -m enterpriseiq run --output artifacts/e1
.\.venv-e2\Scripts\python.exe -m enterpriseiq.forecast
```

Open `artifacts/e1/kpis.md` and `artifacts/e5/benchmark.json`. On Linux, create the environment with `python3.12 -m venv .venv-e2` and use `.venv-e2/bin/python`. Windows 3.12.0 was exercised locally.

## Full release check, including database mutation tests

```powershell
.\.venv-e2\Scripts\python.exe scripts/check_release.py
```

This command starts a new PostgreSQL 17 container from the pinned image with a generated password and a random loopback port. It runs the whole pytest suite on that instance, builds the warehouse from fresh seeded inputs, runs dbt tests, generates dbt documentation, reconciles four layers, and exports the decision report and public forecast. It compares rebuilt outputs with the approved releases, allowing only the newly assigned ingestion ID in the decision brief. It stops the temporary container on success or failure. Use a fresh checkout for this command so its generated dbt target files are separate from regular development.

Each run prints its own `artifacts/release/run-…` directory. A successful run contains `summary.json`, `regression.xml`, `decision_report.md`, `benchmark.json`, and the warehouse reconciliation. A failed stage exits nonzero and names its local log. Original source snapshots and the presentation database stay separate. If the process is forcibly terminated, `docker ps --filter label=enterpriseiq.purpose=release-test` identifies the temporary instance. [Runner](../scripts/check_release.py) · [Local clean-build evidence](../reports/e5/clean-build.json)

The GitHub workflow invokes the same check on a temporary runner and validates PBIR against Microsoft's schemas. Push, pull request, manual dispatch and a Monday 06:17 UTC schedule are configured with read-only repository permissions. Reports and test counts are configured for 14-day retention. Standard Actions job status exposes failures. The v1.0.0 push run passed and uploaded `enterpriseiq-verification`. To verify the first scheduled execution, filter the workflow history by the `schedule` event and check its conclusion on `main`. [Hosted run 47440963164](https://github.com/reginoldraj7777-code/EnterpriseIQ/actions/runs/47440963164) · [Workflow](../.github/workflows/verify.yml)

## Open the interactive retail demo

For a **new dedicated demo warehouse**, use the existing E2 bootstrap. The E2 run refreshes its raw tables. For a populated approved warehouse, start its existing container and go directly to the report command.

```powershell
. .\scripts\e2-env.ps1
docker compose up -d --wait
.\.venv-e2\Scripts\python.exe -m enterpriseiq.e2 run
.\.venv-e2\Scripts\python.exe -m enterpriseiq.decision_report
```

Open `powerbi/EnterpriseIQ.pbip` in compatible Power BI Desktop, choose the PostgreSQL source and refresh. The checked-in PBIP excludes the private import cache. Use local credentials when Desktop prompts. Check the source banner and cleared total of €41,975 revenue, €1,055 gross profit and 176 orders. If PostgreSQL connectivity fails, inspect the Compose health state first. Keep the existing password together with its volume. The full model and connector procedure is in the [Power BI runbook](../powerbi/README.md).

The report export defaults to `artifacts/e4/decision_report.md`. Optional drilldowns include `--region North --channel Web`. The E4 release verifier checks the original warehouse load ID. Use the full release check above to validate a newly generated load. For source fixture tests, operational recovery, explicit fallback and earlier evidence, see [E1 testing](08_TESTING.md), [E2 verification](11_E2_IMPLEMENTATION_AND_VERIFICATION.md), and [E4 commands](../reports/e4/README.md).
