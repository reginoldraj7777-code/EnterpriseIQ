# E4 · Decision intelligence

**Finance decision.** Inspect the premium kit’s effective costs first. Test a smaller discount on eligible orders before rolling it out. The [exported decision brief](decision_report.md) follows the approved Power BI profitability page from the margin decline to an exact accounting bridge, five drilldowns, a quantified pilot and its guardrails. All business records are synthetic.

## Reproduce the investigation

From the repository root, use the E2 Python environment and the existing, populated PostgreSQL/dbt warehouse. The E2 adapter reads the local connection settings. If the warehouse is stopped, start Docker Desktop and run `docker compose --env-file .env.e2 start postgres`. For a new environment, follow the [E2 setup](../../README.md) first.

```powershell
.\.venv-e2\Scripts\python.exe -m enterpriseiq.decision_report
.\.venv-e2\Scripts\python.exe -m enterpriseiq.decision_report --baseline 2026-01 --comparison 2026-02 --region North --channel Web --cap-pct 10 --loss-pct 10 --output-dir artifacts/e4/north-web
.\.venv-e2\Scripts\python.exe scripts/verify_e4.py
```

The first command writes `artifacts/e4/decision_report.md`. The second investigates the same population in both months. In the North + Web example, the report shows January revenue of €2,575 and profit of €1,015, followed by February revenue of €3,710 and profit of €40. For an alternative scenario, change the ceiling or assumed volume loss. The CLI also accepts exact product, customer segment and promotion-group labels from the report. An empty comparison or failed reconciliation stops the export and preserves any earlier report. Use `--output-dir reports/e4` to reproduce the included company-wide brief.

## Method and acceptance

- **Source and grain.** One read-only, repeatable-read transaction selects completed sales lines, dimensional labels, load metadata and monthly controls. Sales region comes from the order. The query reads the existing fact with its refunds already allocated. [Investigation SQL](../../src/enterpriseiq/sql/investigate_margin.sql)
- **Accounting.** Net revenue equals gross sales less discounts and merchandise refunds. Restocks reverse original unit cost. Gross profit equals net revenue less COGS. The runner verifies unique line IDs, unit arithmetic and monthly totals before applying filters. Each dimension allocates the same change independently. [Calculation code](../../src/enterpriseiq/investigation.py)
- **What-if.** The default 10% ceiling is a midpoint between the configured 5% and 15% monthly offers. The ceiling applies only where it reduces the original unit discount and is rounded to the nearest cent, half up. Refunded units are repriced too. The default 10% volume loss is an illustrative sensitivity applied only to affected lines. The two demand assumptions are independent cases. [Scenario assumptions](../../docs/07_SCENARIO_AND_ASSUMPTIONS.md)
- **Verification.** Both months tied to the accepted E2 source totals. The bridge and filtered North + Web outputs tied to recorded E3 Desktop DAX. An independent SQL calculation reproduced revenue and profit for both scenarios. A second generation reproduced the released report. [Acceptance record](acceptance.json) · [Verification script](../../scripts/verify_e4.py)
- **Regression.** The suite passed 84 tests, including 12 E4 cases covering price and refund interactions, restocking, ambiguous cost comparisons, empty slices, bad inputs and preservation of an earlier export on failure. Three opt-in E2 mutation tests were skipped. [Regression evidence](regression.xml)
- **Limits.** Comparisons cover two synthetic order months through 15 March 2026. Sales and expenses outside modeled merchandise economics, customer acquisition traffic, supplier invoices, return reasons and measured price elasticity are unavailable. A live commercial pilot would be needed to estimate realized impact.
