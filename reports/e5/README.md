# Forecast benchmark · U.S. monthly vehicle sales

**Keep the seasonal baseline for this evaluation.** Last year's same month had the lowest validation MAE, so it was selected before the final test. It missed the next month's actual by an average of **97.59 thousand vehicles** over the 36 test months. The seasonal-level candidate subsequently scored better on that holdout. Switching after seeing those outcomes would require a new evaluation period.

![Observed monthly sales, seasonal baseline and prediction band from January 2023 to December 2025](vehicle-sales.png)

| One-month forecast | Selection MAE | Test MAE | Test RMSE | Test WAPE | Test bias |
|---|---:|---:|---:|---:|---:|
| Previous month | 165.88 | 132.95 | 171.56 | 9.76% | −5.00 |
| Same month last year · selected | 55.67 | 97.59 | 117.78 | 7.17% | −67.92 |
| Recent level × seasonal factor | 67.59 | 83.81 | 106.51 | 6.16% | −69.63 |

MAE, RMSE and signed mean error (forecast minus observed) use thousands of vehicles. WAPE is the sum of absolute errors divided by total observed sales. The selected model tended to underforecast in 2023–25.

The [Excel accuracy review](forecast-review.xlsx) includes the observed months from 2022–25. Each test row links to the same month of the prior year and calculates signed, absolute and squared errors. The summary recomputes all four metrics over the 36 test rows. Formula results were checked against Python, including an edited observation and restoration of the released values. Native Excel Desktop was not exercised.

## Chronological design

- **2000–14** supplies history before evaluation. For each target month, all three forecasts see only observations strictly before the target. Past actuals become available for the following origin. This is a rolling one-month task.
- **2015–19 · 60 forecasts per method.** Select the method with the lowest average absolute error. The candidate uses three trailing annual cycles. For each calendar month it takes the median ratio to each cycle's mean, estimates a recent level from the last three deseasonalized months, and reapplies the target month's factor.
- **2020–22 · 36 calibration errors.** Freeze the selected model's two-sided empirical error radius at the 34th smallest absolute error (the finite-sample rank for 90%). These volatile years produce a wide radius of **620.106 thousand vehicles**.
- **2023–25 · 36 held-out forecasts per method.** Report all models, with selection and interval fixed. An actual outside the selected interval triggers an anomaly review. All 36 actuals fell inside it. The wide band limits sensitivity. There are no verified anomaly labels or measured incident-detection accuracy. A regression test injects a future shock to verify flagging and absence of target leakage.
- **Archived next forecast.** From December 2025 the model projected January 2026 sales of **1,141.587 thousand**, with a range of **521.481 to 1,761.693 thousand**. This illustrates the forecast entry point at the archived cutoff.

The U.S. aggregate comes from a revised historical snapshot. Rolling origins reproduce observation order but do not reconstruct the vintages or release lags available to a forecaster at the time. Coverage across a trending time series has no guaranteed future probability. The holdout result supplies no accuracy claim for the synthetic retail business. [Source contract](../../data/e5/README.md)

From the repository root, run `python -m enterpriseiq.forecast` in the installed environment. The default destination is `artifacts/e5/benchmark.json`. Every scored origin, target, forecast, actual, model score and final interval is inspectable. The optional figure can be regenerated with `python scripts/plot_e5.py` in an environment with Matplotlib 3.10.9. [Release benchmark](benchmark.json) · [Calculation code](../../src/enterpriseiq/forecast.py)
