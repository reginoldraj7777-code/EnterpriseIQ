# Historical vehicle sales · E5 only

U.S. Bureau of Economic Analysis, *Total Vehicle Sales* (TOTALNSA), Supplemental Estimates, Motor Vehicles. Retrieved from the Federal Reserve Bank of St. Louis in December 2026. FRED labels the series public domain with citation requested. [Series and rights](https://fred.stlouisfed.org/series/TOTALNSA) · [Published observations](https://fred.stlouisfed.org/data/TOTALNSA)

The frozen CSV contains 312 consecutive monthly U.S. observations, January 2000 through December 2025 inclusive. One row represents aggregate new vehicle sales in **thousands of vehicles**, without seasonal adjustment. The first-of-month key labels the entire calendar month. There are no foreign keys, missing values, currency amounts or timezone conversions. These are aggregate sales, a proxy for realized demand under prevailing supply constraints.

For source replication, select that inclusive range from the published table, retain its reported decimals and use the headers `month,thousand_vehicles`. The SHA-256 of the UTF-8 snapshot with LF line endings is `5fd2318d2c51d8eb1627e6385029a62863f9eb4375f639a24f413aaa151535b9`. FRED may revise history. Use the included file to reproduce the reported benchmark.

E5 reads this series directly. The E1 generator, E2 warehouse, Power BI semantic model and synthetic January/February 2026 decision case use their original data only.
