# EnterpriseIQ

**Why did revenue grow while gross profit fell?** EnterpriseIQ traces that question from individual order lines to reconciled financials, a Power BI investigation and a management decision. A separate public-data benchmark demonstrates how to evaluate a demand forecast before relying on it.

![Profitability Investigation in Power BI Desktop, showing the profit bridge, product changes and margin](reports/e3/visuals/after/Profitability%20Investigation.png)

[v1.0.0 release notes](RELEASE_NOTES.md)

## Two-minute portfolio walkthrough

| Time | Open | What to look for |
|---|---|---|
| 0:00–0:30 | [Executive, profitability and customer dashboards](reports/e3/README.md) | February synthetic net revenue rose 9.32% while margin fell from 38.32% to 2.51%. The default cards show the latest populated month. |
| 0:30–1:05 | [Management decision brief](reports/e4/decision_report.md) | Follow the €13,658.50 profit decline to the premium kit, inspect the cost-rate calculation, then compare the discount pilot under two volume assumptions. |
| 1:05–1:40 | [Public demand forecast](reports/e5/README.md) · [Excel accuracy review](reports/e5/forecast-review.xlsx) | Inspect the validation winner, its 36 holdout errors and the wide prediction band. The Excel formulas reproduce the selected model's metrics from monthly values. |
| 1:40–2:00 | [Verification evidence](reports/e5/clean-build.json) | A new PostgreSQL container rebuilt the financial model, passed 95 Python tests and 183 dbt tests, and reproduced the decision report and forecast. |

[Two-minute narrated demonstration](docs/16_INTERVIEW_DEMO.md)

## Business impact and evidence

| Evidence type | Finding | Decision it supports |
|---|---|---|
| Observed in the **synthetic retail case** | The premium kit accounted for €11,198 of the profit decline. Higher unit costs at February quantities explain €11,064 of the €17,236 COGS increase. | Inspect effective purchase costs and supplier invoices first. |
| **Simulated intervention** | A 10% discount ceiling increased modeled February profit by €1,825 at fixed volume and €1,689.80 with a 10% volume loss on affected lines. | Pilot the ceiling, measure profit per eligible account and monitor conversion. Realized savings and demand response remain unknown. |
| **Measured historical forecast error** | On 36 held-out U.S. vehicle-sales months, the selected seasonal baseline had MAE of 97,587 vehicles and WAPE of 7.17%. The seasonal-level candidate achieved 6.16% WAPE on the same holdout. | Preserve the validation-based choice and evaluate the challenger prospectively. |
| **Measured engineering result** | 588 completed sales lines reconciled to source and warehouse figures. A clean local run passed all 95 Python tests, including the three database mutation tests. | Rebuild and inspect the analysis without access to the original developer database. |

## Architecture

```mermaid
flowchart LR
    A["Seeded retail extracts · ten tables"] --> B["Contracts and financial validation"]
    B --> C["SQLite and independent source KPIs"]
    B --> D["PostgreSQL raw → dbt star marts"]
    C --> E["Four-layer reconciliation"]
    D --> E
    D --> F["Power BI · 58 DAX measures"]
    D --> G["Margin investigation → management report"]
    H["Public BEA vehicle sales · 312 months"] --> I["Rolling forecasts and anomaly review"]
    I --> J["Benchmark, chart and Excel review"]
```

Retail amounts use integer EUR cents. Refunds follow the original order cohort and restocked units reverse their original costs. The forecast dataset never enters the commercial warehouse. [Architecture and grains](docs/03_ARCHITECTURE_AND_DATA_MODEL.md) · [KPI dictionary](docs/06_KPI_DICTIONARY.md) · [Retail provenance](data/README.md) · [Public-series provenance](data/e5/README.md)

## Reproduce locally

From the repository root in PowerShell with Python 3.12:

```powershell
py -3.12 -m venv .venv-e2
.\.venv-e2\Scripts\python.exe -m pip install -r requirements-e2-lock.txt
.\.venv-e2\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .
.\.venv-e2\Scripts\python.exe -m enterpriseiq.forecast
```

For the complete check, start Docker's Linux engine and run:

```powershell
.\.venv-e2\Scripts\python.exe scripts/check_release.py
```

The runner uses a disposable, loopback-only PostgreSQL instance and prints the evidence directory. To refresh the interactive report, use the separate demo-warehouse instructions. [Cold start, automation and Power BI setup](docs/14_REPRODUCIBILITY.md) · [Power BI project](powerbi/EnterpriseIQ.pbip) · [Investigation SQL](src/enterpriseiq/sql/investigate_margin.sql)

## Scope and limitations

The retail and pricing evidence covers two synthetic order months. The independent U.S. forecast uses revised public observations and one-month-ahead rolling tests. The interval covered all 36 holdout months but was too wide to demonstrate sensitive anomaly detection. The approved E3 report carries disclosed manual interaction limits. Power BI Service deployment and production-scale performance remain unverified.

GitHub Actions verified the published v1.0.0 commit `f6492b84f3e2721a3cb1a1531fb2ae19bc7e4200` on push. All 95 Python tests and 183 dbt tests passed. The Monday 06:17 UTC schedule was active at the 4 December 2026 release check, with zero scheduled runs recorded. [Hosted run 47440963164](https://github.com/reginoldraj7777-code/EnterpriseIQ/actions/runs/47440963164) · [Final requirements audit](docs/15_RELEASE_AUDIT.md) · [Execution tracker](docs/05_EXECUTION_TRACKER_AND_HANDOFF.md)
