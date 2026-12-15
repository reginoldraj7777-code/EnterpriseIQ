![EnterpriseIQ — Power BI profitability analysis and a synthetic gross profit bridge](portfolio/cover.webp)

**Revenue grew 9.32%. Why did gross profit fall by €13,658.50?** In this synthetic retail case, higher sales couldn’t offset rising costs, discounts and refunds. I’d check supplier invoices for changes in unit costs first.

[Power BI gallery](reports/e3/README.md) · [Decision brief](reports/e4/decision_report.md) · [Investigation SQL](src/enterpriseiq/sql/investigate_margin.sql) · [Run locally](#run-locally)

![Power BI profitability report with the monthly profit bridge and changes by product, region and channel](reports/e3/visuals/after/Profitability%20Investigation.png)

## Follow the money

1. **Start with the product.** The premium kit accounted for €11,198 of the decline. Check whether the loss came from selling a different mix or paying more per unit.
2. **Hold quantities constant.** At February quantities, higher unit costs account for €11,064 of the €17,236 increase in cost of goods sold. The rest reflects volume and mix.
3. **Test a pricing decision.** The [discount scenario](reports/e4/decision_report.md) compares a 10% ceiling at fixed volume and with fewer units sold. A pilot would need to track conversion as well as profit per eligible account.

## From source rows to Power BI

Ten synthetic source tables feed PostgreSQL and **28 dbt models**. I reconciled **588 completed sales lines** across the sources, SQLite, PostgreSQL and dbt marts. The [Power BI project](powerbi/EnterpriseIQ.pbip) uses **58 DAX measures across 3 pages**.

Refunds follow the original order cohort. Restocking reverses the original cost. The warehouse stores amounts in integer euro cents so that a rounding difference can’t hide a reconciliation error.

[Data model](docs/03_ARCHITECTURE_AND_DATA_MODEL.md) · [KPI definitions](docs/06_KPI_DICTIONARY.md) · [Source data](data/README.md) · [CI workflow](.github/workflows/verify.yml) · [Release evidence](reports/e5/clean-build.json)

## Independent demand forecast

The forecasting exercise uses [public US vehicle sales](data/e5/README.md), separately from the retail warehouse. I selected a seasonal baseline on validation data and measured **7.17% weighted absolute percentage error (WAPE) over 36 held-out months**. A challenger did better on the holdout. Changing the winner after seeing those results would bias the comparison.

[Forecast method](reports/e5/README.md) · [Forecast chart](reports/e5/vehicle-sales.png) · [Excel error analysis](reports/e5/forecast-review.xlsx)

## Run locally

From the repository root in PowerShell with Python 3.12, reproduce the forecast first.

```powershell
py -3.12 -m venv .venv-e2
.\.venv-e2\Scripts\python.exe -m pip install -r requirements-e2-lock.txt
.\.venv-e2\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .
.\.venv-e2\Scripts\python.exe -m enterpriseiq.forecast
```

Start Docker’s Linux engine for the full check. The runner creates a disposable local PostgreSQL instance.

```powershell
.\.venv-e2\Scripts\python.exe scripts/check_release.py
```

The [release CI run](https://github.com/reginoldraj7777-code/EnterpriseIQ/actions/runs/47440963164) passed **95 Python and 183 dbt tests**. For interactive refresh, follow the [Power BI and demo database setup](docs/14_REPRODUCIBILITY.md). The retail case covers two months. The [release notes](RELEASE_NOTES.md) document report interaction limits.

[Reginold Raj Malge](https://github.com/reginoldraj7777-code) · [All projects](https://github.com/reginoldraj7777-code#selected-projects)
