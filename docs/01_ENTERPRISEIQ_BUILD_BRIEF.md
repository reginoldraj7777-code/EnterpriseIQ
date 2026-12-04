# ENTERPRISEIQ — Independent Project Build & Handoff Brief
**Final name:** EnterpriseIQ  
**Positioning:** Cross-Industry Business Intelligence, Growth Analytics & Decision Engineering  
**Planned repository:** `enterpriseiq`  
**Priority:** **Build first**  
**Recorded status (7 Nov 2026):** Approved project concept; no implementation verified in the supplied chat.

## A. Why this project exists
**Employer problem:** Sales, customers, marketing, expenses and operational records live in separate systems. Departments disagree about KPIs. Dashboards show a decline but do not explain what is causing it or what managers should do next.

**Headline investigation:** *Revenue is rising but gross margin is falling. Which products, regions, promotions, returns, or customer segments account for the change—and what response is justified by the evidence?*

**What this must prove:** stakeholder-focused problem definition; data engineering; trusted business definitions; Excel/SQL/Python/Power BI; financial and customer analytics; cause investigation; repeatable reporting; responsible forecasting and experiments. It targets BI, Data Analyst, BA, Product/Growth, Finance, and Data/Analytics Engineering roles across sectors.

## B. Stakeholders and decisions
| Persona | Question the system must answer | Evidence to provide |
|---|---|---|
| Executive/finance lead | What changed in revenue, cost, margin and budget-versus-actual? | Reconciled KPI definitions, decomposition, variance reports |
| Commercial/growth lead | Which products, channels, customers and campaigns drive performance? | Drilldowns, cohorts, funnels, segmentation and comparable periods |
| BI/data lead | Can we trust the figures and reproduce them next week? | Data dictionary, validation, lineage, automated tests and refresh outcomes |
| Analyst | What should the company investigate or change? | Root-cause investigation, assumptions, scenarios and actionable report |

## C. Functional modules — target end state, not all MVP requirements
| Module | Final planned capability |
|---|---|
| Data integration | Ingest CSV, Excel, database and API sources; schedule/incremental loads; validate schemas and source versions |
| Data engineering | PostgreSQL, SQL transforms, dbt models/tests, conformed dimensions, star schemas, lineage and documentation |
| Data quality | Duplicate/missing/invalid-date checks, source-to-report reconciliation, quality indicators, controllable failure fixtures |
| Enterprise BI | Power BI semantic model; DAX measures, drilldown/filtering, row-level security where appropriate |
| Financial analytics | Revenue, expenses, gross margin, budget/actual, discount/returns impact and product/region profitability |
| Customer analytics | Segments, repeat purchases, retention, churn risk, estimated lifetime value if supported |
| Product & growth | Acquisition/channel analysis, conversion funnels, pricing, statistically sound A/B experiments where supported |
| Predictive analytics | Baseline vs model demand forecasts, anomaly detection, documented uncertainty and scenarios |
| Investigation workspace | KPI issue selection → drilldown and hypotheses → tested drivers → scenario → management recommendation |
| Reporting automation | Refresh checks, validation alerts, scheduled management summary/export |

**Avoid meaningless feature breadth:** implement a functioning analytic vertical slice before adding the later domain packs.

## D. Data strategy and cross-industry scope
A public, properly licensed e-commerce dataset such as **Olist** was mentioned as a possible starting point (candidate, not yet chosen). Any European local, financial, or customer data generated for the project must be labeled **synthetic**.

The eventual demonstration packs are:

1. **Retail/e-commerce:** omnichannel orders, categories, prices, discounts, returns, margins, geography.
2. **SaaS/product:** activation, event usage, subscriptions, retention/churn, product funnels.
3. **Finance/insurance:** transaction quality, portfolio/exposure and risk-oriented reporting.
4. **HR/people analytics:** recruitment funnel, attrition, headcount and workforce KPIs.

These require **domain-specific schemas and metric definitions**. Their presence in the roadmap does **not** mean four working datasets are already available. Start with **one well-validated retail/commercial scenario** and extend by repeatable adapters.

**Source contract for every dataset:** origin/link or generator; license; refresh timestamp; table grain; primary/natural keys; foreign keys; currency/timezone; quantity and units; null policy; known limitations; synthetic/public flag.

## E. High-level architecture
```text
CSV / Excel / database / approved APIs
               ↓
        Raw ingestion + logs
               ↓
   Source validation / quarantines
               ↓
          PostgreSQL raw
               ↓
     dbt staging → marts/star schema
               ↓
  Verified KPI + quality semantic layer
         ↙                 ↘
 Power BI/DAX dashboard       Investigation service
         ↘                 ↙
      Business report + what-if scenarios
               ↓
      Recorded findings and limitations
```

**Core tools recommended in the final conversation:** Excel, SQL, Python/pandas, PostgreSQL, dbt Core, Power BI/Power Query/DAX, scikit-learn, FastAPI, Docker and GitHub Actions. Databricks or Microsoft Fabric is **optional**; do not introduce an expensive subscription into the critical path.

**Candidate model elements for design discussion (not yet formally agreed):** customers, orders, order lines, products, dates, channels, promotions, costs/budgets, and returns; use dimension/fact grains that preserve correct totals. Final names, metrics and cardinalities must be decided and documented in Milestone 1.

## F. Signature workflow — what makes this a portfolio product
1. A validated report detects declining gross margin for a region/category.
2. Analyst chooses the period, baseline, comparable segments and KPI definition.
3. System traces relevant discounts, return rates, cost changes and category/customer mix.
4. It identifies **observations** and separately labels **hypotheses** (not assumed causal claims).
5. Analyst tests a counterfactual/what-if assumption, such as a smaller discount or lower returns rate.
6. System produces a short management report with metric evidence, assumptions, uncertainty, and next-action recommendation.
7. Inputs, SQL logic, and reconciliation tests are inspectable in the repo.

## G. Proposed milestone ladder (execution plan)
| Milestone | Deliverable | Gate before moving on |
|---|---|---|
| **E1 — Scope and data trust** | Problem statement, selected dataset/license, dictionary, KPI definitions, repo/environment, minimal schema and raw validation fixture | Data can be loaded reproducibly; at least one injected bad record is flagged |
| **E2 — Trusted analytics model** | SQL/dbt staging, star schema, revenue/cost/margin measures, source/SQL reconciliation | Primary keys/joins/grains tested; no duplicate revenue totals |
| **E3 — Working BI experience** | Power BI executive, customer/growth and financial performance report structure, relevant drilldowns | Three core KPIs agree between raw, SQL and Power BI |
| **E4 — Investigation experience** | Evidence-based driver drilldown, hypotheses, scenario calculations and exported decision report | Demonstrate the margin investigation end to end |
| **E5 — Predict, harden and publish** | Justified forecast/anomaly baseline, tests, CI, demo, screenshots, README and case study | Model has valid split/evaluation; cold-start instructions work |
| **Later domain extensions** | SaaS, finance and HR demonstration adapters | Each has real schema definitions and traceable inputs; no false universality |

**Important:** The labels above are **implementation planning aids** extracted from the agreed scope; exact dates and completion percentages were not established.

## H. Non-negotiable acceptance tests
- **Dirty-data detection:** introduce an intentional duplicate, invalid date, or missing key and show an actual validation failure, with a traceable report.
- **Three-layer reconciliation:** compare at least **three core KPIs** across original source data, SQL model and Power BI output; document formula and tolerance.
- **Correct financial arithmetic:** avoid double counting via fact grain, joins, returns, tax, freight and currency conventions; document what “revenue” and “margin” mean in this dataset.
- **Functional investigation:** user can move from changed KPI through drivers and an explicit scenario to a management recommendation, with no decorative dead-end buttons.
- **Trustworthy forecasting:** if implemented, time-aware evaluation, relevant simple baseline, no future leakage, error measures and honest limitations.
- **Runnable from scratch:** documented dependencies, seeded sample, schema build, pipeline run, report instructions, passing tests, and screenshots/video matching the working state.

## I. Required GitHub / recruiter evidence
`README.md` with value proposition and a 2–3 minute demo path; architecture figure; source/data license README; reproducible data loader; SQL/dbt models; KPI dictionary; test suite; business questions and investigation SQL; Power BI source/report files or transparent import instructions; screenshots; a compact decision case study; benchmark reports; limitations; a minimal clean-run recipe.

**Resume proof template (DO NOT fill numbers until verified):**
> Engineered an end-to-end analytics platform integrating **[N verified]** records across **[N verified]** sources, reconciling **[N tested]** KPIs and improving **[measured process metric]** with SQL, Python, dbt and Power BI.

Never call synthetic business turnover “client revenue” or hypothetical efficiency “real company savings.”
