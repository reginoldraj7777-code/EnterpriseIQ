# E2 reconciliation — SYNTHETIC

Result: **PASS**

All amounts are EUR cents. Gross margin is percentage, rounded to six decimals.

| Layer | Period | Gross sales | Net revenue | COGS | Gross profit | Gross margin % |
|---|---|---:|---:|---:|---:|---:|
| source_python | 2026-01 | 3940000 | 3839750 | 2368400 | 1471350 | 38.318901 |
| source_python | 2026-02 | 5045000 | 4197500 | 4092000 | 105500 | 2.513401 |
| e1_sqlite | 2026-01 | 3940000 | 3839750 | 2368400 | 1471350 | 38.318901 |
| e1_sqlite | 2026-02 | 5045000 | 4197500 | 4092000 | 105500 | 2.513401 |
| postgresql_raw | 2026-01 | 3940000 | 3839750 | 2368400 | 1471350 | 38.318901 |
| postgresql_raw | 2026-02 | 5045000 | 4197500 | 4092000 | 105500 | 2.513401 |
| dbt_mart | 2026-01 | 3940000 | 3839750 | 2368400 | 1471350 | 38.318901 |
| dbt_mart | 2026-02 | 5045000 | 4197500 | 4092000 | 105500 | 2.513401 |
