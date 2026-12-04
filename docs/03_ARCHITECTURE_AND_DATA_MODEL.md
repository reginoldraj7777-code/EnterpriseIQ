# EnterpriseIQ architecture and data model

## Release architecture

The retail pipeline has a single accepted contract for completed merchandise sales. Independent calculations reconcile the source records, SQLite, PostgreSQL raw schema and dbt marts. Power BI imports six marts and applies its date table, six relationships and 58 DAX measures. The E4 read-only investigation reads the same snapshot at order-line grain, checks the monthly controls and exports a management decision. Financial amounts retain integer cents through reconciliation.

The predictive module reads a separate monthly U.S. vehicle-sales CSV. It validates continuity and units, makes a forecast at each historical origin, calibrates an error band, and exports predictions and evaluation evidence. The test/CI runner creates a new database container, rebuilds the synthetic case and checks both analysis paths. This isolates mutation tests from presentation data. [Architecture diagram](../README.md#architecture) · [Warehouse model](12_E2_SEMANTIC_MODEL.md) · [Forecast source contract](../data/e5/README.md)

## E1 ingestion architecture

```mermaid
flowchart LR
    C[TOML config + fixed seed] --> G[Python synthetic generator]
    G --> S[Ten CSV sources + manifest]
    S --> V[Contract + relational + financial validation]
    V -->|invalid batch| R[Reject + quality findings; retain previous DB]
    V -->|valid batch| D[Temporary SQLite database + constraints]
    D --> K[SQL KPIs]
    S --> P[Independent Python source totals]
    K --> Q[Exact reconciliation + integrity checks]
    P --> Q
    Q --> O[Atomic DB replacement + KPI reports + run manifest]
```

Each run is a full refresh, not an append. CSVs are parsed and validated in memory. All structural/type findings are collected first; foreign keys are checked only when structural checks pass, and financial rules run only when relationships are valid. A malformed parent does not trigger a cascade of misleading business-rule errors. Findings include table, CSV record ordinal (header = 1), issue code, message, and record where available. For quoted multiline CSVs, the row reference is the logical record ordinal, not the physical file line.

Any error rejects the entire batch. Valid rows are not selectively loaded because that could orphan facts or understate financial totals. Raw extracts are preserved; issue reports provide the rejected-record evidence. The quality status describes **source validation**, not every subsequent filesystem operation. A failed operational load exits nonzero. Database replacement is atomic on the local filesystem; database and separate report files are not a single multi-file transaction. One writer per destination is required. File locks (including an open database viewer) can prevent replacement; close readers and rerun.

Schema identifiers are fixed in code; row values use parameterized INSERTs. Runtime SQL comes from packaged files. Primary/foreign keys and CHECK constraints provide a second layer of protection. Python enforces dates, cost intervals, aggregate quantities and capture/refund reconciliation beyond SQLite's base constraints.

## Relationships and grain

```mermaid
erDiagram
    regions ||--o{ customers : home_region
    regions ||--o{ orders : sales_region
    channels ||--o{ orders : channel
    customers ||--o{ orders : places
    orders ||--|{ order_items : contains
    products ||--o{ order_items : sold_as
    products ||--|{ product_costs : cost_history
    product_costs ||--o{ order_items : cost_snapshot
    promotions o|--o{ order_items : optional_offer
    orders ||--o{ payments : captured_in
    order_items ||--o{ returns : partially_returned
```

| Table | Grain / primary key | Important relationship |
|---|---|---|
| regions | One sales/home region / region_id | 1:N to orders and customers |
| channels | One channel / channel_id | 1:N to orders |
| customers | One synthetic account / customer_id | Home region, 1:N orders |
| products | One catalog SKU / product_id | 1:N cost versions and lines |
| product_costs | One SKU and inclusive non-overlapping validity interval / cost_id | Line references exactly one valid cost version |
| promotions | One offer and validity interval / promotion_id | Optional 0:1 offer per line |
| orders | One commercial order / order_id | Customer, sales region, channel |
| order_items | One order line / order_item_id | SKU, cost version, optional promotion |
| payments | One settled capture / payment_id | Multiple captures may settle one completed order |
| returns | One refunded partial return / return_id | Multiple partial returns may refer to one line |

Order region is a sales attribution snapshot, independent of later customer-address changes. This generator sets it equal to the home region; the schema does not require equality. Products may occur on multiple lines in one order. Do not impose a false `(order_id, product_id)` uniqueness rule.

Financial calculations aggregate returns per line before joining. Orders and cost records join many-to-one to lines. Payments are validated separately and never joined raw into sales aggregation. This avoids both capture and return fanout. Dates are ISO business dates; no event-level time-zone conversion is modeled.

## Source of truth and lineage

`config/e1.toml` and `sources.py` define the synthetic extract. `contracts.py` defines accepted types and relations. Source CSVs are the authoritative input for each run; a generator manifest is descriptive provenance, not a trusted substitute for validation. `schema.sql` defines the local relational store; `kpis.sql` and the KPI dictionary define the metric contract. `metrics.source_metrics` is an independent implementation used for reconciliation.

Input SHA-256 hashes and config are recorded in `run_manifest.json`. A canonical logical database hash serializes every table sorted by primary key. Reproducibility compares data content, not SQLite binary-file headers. Execution time/environment belong to verification evidence, not deterministic source files. No source refresh timestamp is fabricated: the synthetic observation cutoff is 2026-03-15; the actual verification execution timestamp is stored in `verification.json`.

## Planned end state — not implemented

```text
CSV / Excel / approved APIs → raw landing and contracts → PostgreSQL raw
  → dbt staging → conformed dimensions / fact marts → tested semantic metrics
  → Power BI / DAX and an investigation workspace → management decision reports
```

E2 transition: retain business keys, replace ISO TEXT dates with PostgreSQL DATE and monetary integers with BIGINT, retain EUR and integer-cent arithmetic, replace `substr` with date-truncation appropriate to PostgreSQL, and replace SQLite PRAGMAs with PostgreSQL constraint checks. Add run metadata, raw/staging schemas and versioned migrations. Model line facts, payment facts and return facts separately with conformed dimensions. Reuse the fixed-seed sources and exact financial fixtures to verify PostgreSQL/dbt totals against the E1 baseline.

E2 must not silently change the cohort-return or COGS-restocking policy. If finance chooses ledger-period recognition, create a distinct metric contract and reconciliation rather than reusing the existing names ambiguously. Power BI and three-layer reconciliation belong to E3. No PostgreSQL, Docker, dbt, Power BI, cloud or API integration was installed or claimed for E1.
