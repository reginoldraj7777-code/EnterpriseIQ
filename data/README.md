# E1 source inventory — SYNTHETIC

All ten tables originate in `src/enterpriseiq/sources.py`, using Python's local `random.Random(seed)` instance. No public dataset was downloaded; no real people, companies, payment instruments, addresses or identifiers are represented. The names and relationships are scenario fixtures.

**Data-use/license status:** generated fixture data are dedicated to CC0-1.0 for unrestricted demonstration and testing. This statement applies only to the generated synthetic records, not to existing project documentation or third-party tooling. There is no third-party dataset license to inherit. A future public dataset requires a separate source and license review before integration.

| Sources | Owner/source of truth | Grain and coverage |
|---|---|---|
| regions, channels, customers, products | Local generator / scenario contract | Synthetic business reference entities |
| product_costs, promotions | Local generator / scenario contract | Explicit Jan/Feb 2026 validity intervals |
| orders, order_items | Local generator / scenario contract | January and February 2026 order cohorts |
| payments | Local generator / scenario contract | Successful original captures, including split captures |
| returns | Local generator / scenario contract | Refunded merchandise returns through 2026-03-15 |

Default destination: `artifacts/e1/source/`; do not commit large regenerated extracts or databases. Compact source hashes, row counts and actual run evidence are retained in `reports/evidence/`. Raw files are UTF-8 CSV with headers, LF output line endings and ISO dates. Units are pieces and integer EUR cents. Dates represent Europe/Berlin business dates without times; no timezone offset is stored. Blank `order_items.promotion_id` is the only allowed null. Empty returns or promotions are valid when no relationships require records; all other tables require at least one row.

The source manifest stores the full configuration, generator version, provenance and file hashes. The logical observation cutoff is fixed rather than taken from the wall clock. The actual execution timestamp is recorded by the verification script. See the data dictionary for every field, and the scenario document for distribution assumptions and limitations.

These are ten related tables from **one synthetic source system/scenario**, not ten independently integrated production systems.
