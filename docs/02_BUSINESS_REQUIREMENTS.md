# EnterpriseIQ E1 — Business Requirements

Status: implemented E1 scope; verified evidence is maintained separately in the completion report. This document elaborates the preserved master continuity and EnterpriseIQ build brief.

## Problem and objectives

Management sees increasing revenue and declining gross margin but cannot trust fragmented commercial extracts. Different treatment of discounts, returns, taxes, and costs can obscure the issue. E1 establishes consistent definitions and traceable source data so the problem can be measured before decision tools are introduced.

Objectives: produce a locally reproducible commercial data foundation, prevent invalid records from contaminating accepted totals, reconcile source and SQL results exactly, and demonstrate the revenue/margin divergence using clearly labeled synthetic data.

## Stakeholders and decisions

| Stakeholder | Decision question | E1 evidence / later capability |
|---|---|---|
| Finance lead | Are revenue and margin measured consistently? | Exact formulas, source/SQL reconciliation, refund and tax rules |
| Commercial lead | Does more sales volume translate into more profit? | Comparable synthetic cohorts and documented scenario assumptions |
| BI/data lead | Can this extract be accepted and reproduced? | Contracts, issue reports, source hashes, tests, transactional database |
| Analyst | Which cost/promotion/return changes merit investigation? | Linked records and known scenario drivers; quantified attribution is E4 |
| Executive sponsor | Is the foundation ready for a trusted BI model? | Pass/fail gates and explicit unimplemented features |

## Use cases

1. Analyst generates a fixed-seed retail extract and loads all ten related tables locally.
2. BI lead supplies a damaged extract, receives CSV row/field-level findings, and verifies that no partial batch is published.
3. Finance compares January/February order-cohort gross sales, net revenue, COGS, gross profit, and gross margin.
4. Reviewer runs tests and independently recreates the sources, database content and KPIs.

## Functional requirements

| ID | Requirement | Acceptance measure |
|---|---|---|
| FR1 | Reproducible source generation with explicit keys/grain | Same config produces identical CSV SHA-256 hashes |
| FR2 | Validate columns, types, duplicates, nulls, relationships, dates, quantity and money | Corruption fixtures rejected with expected issue codes |
| FR3 | Fail closed on an invalid batch | Zero accepted rows; nonzero CLI exit; previous DB bytes unchanged |
| FR4 | Load validated data to SQLite with constraints | All ten source tables loaded; integrity and FK checks succeed |
| FR5 | Calculate the five required KPIs | Hand-calculated financial fixture and exact source/SQL reconciliation pass |
| FR6 | Demonstrate revenue up / gross margin down | Both inequalities pass for the fixed seed and approved config |
| FR7 | Produce inspectable execution evidence | Quality report, database, KPI report, manifest, pytest and repeatability evidence exist |

## Nonfunctional requirements

| ID | Requirement | Acceptance measure |
|---|---|---|
| NFR1 | Small reproducible Windows setup using Python 3.12 | Documented commands execute in a local virtual environment |
| NFR2 | Deterministic financial arithmetic | Integer cents; Decimal percentages; no binary-float currency calculations |
| NFR3 | Maintainable and auditable implementation | Separated modules, type hints, readable SQL and versioned definitions |
| NFR4 | Safe local operation | No embedded credentials, paid services, personal data or network calls at runtime |
| NFR5 | Transparent evidence | Outputs labeled synthetic; no unverified employer, production or performance claims |
| NFR6 | Recoverable refresh | Database built and checked in a temporary file, then atomically replaced |

No production latency, availability, concurrency or throughput SLA is claimed. Acceptance concerns correctness at the included dataset size.

## E1 scope and release gates

E1 includes one synthetic retail scenario, CSV sources, strict full-batch rejection, local SQLite, executable source/SQL KPIs and automated tests. Gross margin is a merchandise measure, not net operating profit. No causal attribution or business intervention is asserted.

E2: PostgreSQL migration, dbt staging/star marts, expanded model tests and source-to-mart reconciliation. E3: Power BI/DAX and three-layer reconciliation. E4: investigation, explicit hypotheses, what-if analysis and management recommendations. E5: justified predictive baselines, CI/hardening and publication. Other sectors require separate appropriate data and definitions.

E1 passes only if the pipeline actually runs, validated records exist in SQLite, financial tests pass, at least three distinct corrupted scenarios fail correctly, two fresh runs agree, and setup/evidence documentation is present. A future full-release requirement (Power BI reconciliation) is not an E1 claim.
