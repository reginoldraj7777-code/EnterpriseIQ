# EnterpriseIQ v1.0.0

This release follows a commercial margin investigation from source records through PostgreSQL, dbt and Power BI to an exported decision brief. A separate public forecasting benchmark evaluates U.S. vehicle demand.

- **Data trust.** On the publication candidate, 95 Python tests passed with zero skips. The isolated PostgreSQL build produced 28 dbt models and passed 183 dbt tests. Four financial layers reconciled, and the decision brief and forecast reproduced.
- **Business intelligence.** Three approved dashboard captures accompany the Power BI project. Native model validation accepted ten tables, six relationships and 58 DAX measures. The report validator accepted 55 definitions and all 66 field projections.
- **Decision support.** In the synthetic case, the premium kit accounted for €11,198 of the €13,658.50 decline in gross profit. The discount intervention is a simulation and requires a commercial pilot.
- **Forecast evaluation.** The selected seasonal baseline achieved 7.17% WAPE on 36 held-out months. The more complex candidate performed better on that holdout after selection was locked.

The public snapshot omits development-machine identifiers and private planning material. PostgreSQL remains the default Power BI connection. Users choosing the optional CSV fallback supply their own export directory. Historical evidence retains its original test verdicts.

The workflow is configured for pushes, pull requests, manual runs and Mondays at 06:17 UTC. The release job passed locally and its workflow passed actionlint. After publication, the push-triggered workflow passed on the tagged commit. At the 4 December 2026 release check, GitHub listed zero scheduled runs. [Hosted run 47440963164](https://github.com/reginoldraj7777-code/EnterpriseIQ/actions/runs/47440963164) · [Release audit and remaining limits](docs/15_RELEASE_AUDIT.md) · [Reproduction guide](docs/14_REPRODUCIBILITY.md) · [Two-minute demonstration](docs/16_INTERVIEW_DEMO.md)
