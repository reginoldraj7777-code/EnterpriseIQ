# Margin investigation · Commercial decision brief

**Synthetic retail data** · 2026-01 to 2026-02 · All completed sales · EUR · Returns observed through 2026-03-15

## Decision for Finance and Commercial

Net revenue moved from **€38,397.50 to €41,975.00** (9.32% change). Gross profit changed by **−€13,658.50** and gross margin moved **-35.81 percentage points**. Synthetic premium kit recorded the lowest product profit movement (−€11,198.00). Its share of units moved from 72.05% to 37.28%.

Finance should first review effective unit costs with Procurement. Test a 10% discount ceiling against the current offer on eligible orders. Start with a limited pilot and review conversion before extending it.

## What changed

| Observed metric | 2026-01 | 2026-02 |
| --- | ---: | ---: |
| Completed orders | 118 | 176 |
| Units sold | 458 | 735 |
| Net revenue | €38,397.50 | €41,975.00 |
| Gross profit | €14,713.50 | €1,055.00 |
| Gross margin | 38.32% | 2.51% |
| Discounts / gross sales | 1.67% | 11.58% |
| Units returned / units sold | 0.87% | 6.12% |

### Gross profit bridge

| Accounting movement | Profit effect | Running profit |
| --- | ---: | ---: |
| Opening gross profit | — | €14,713.50 |
| Gross sales | €11,050.00 | €25,763.50 |
| Discounts | −€5,185.00 | €20,578.50 |
| Merchandise refunds | −€2,287.50 | €18,291.00 |
| Cost of goods sold | −€17,236.00 | €1,055.00 |
| Closing gross profit | — | €1,055.00 |

**Cost diagnostic.** Applying the baseline unit cost of each product to current sold units less restocks gives COGS of €29,856.00. Compared with baseline, changes in quantities and mix account for €6,172.00 of the COGS movement. Applying the observed current unit rates adds €11,064.00. These two components reconcile to the COGS change in the bridge.

## Where profit moved

Read each dimension independently. Each view reconciles to the same profit change. For each month, divide a member’s profit by the whole selected cohort’s net revenue. The pp column shows the difference between those two percentages. Each dimension’s unrounded pp contributions sum to the overall margin change.

### Product

| Member | 2026-01 profit | 2026-02 profit | Profit change | Margin contribution (pp) |
| --- | ---: | ---: | ---: | ---: |
| Synthetic premium kit | €12,525.00 | €1,327.00 | −€11,198.00 | -29.46 |
| Synthetic everyday kit | €2,188.50 | −€272.00 | −€2,460.50 | -6.35 |

### Region

| Member | 2026-01 profit | 2026-02 profit | Profit change | Margin contribution (pp) |
| --- | ---: | ---: | ---: | ---: |
| East | €4,455.50 | €349.50 | −€4,106.00 | -10.77 |
| West | €3,730.00 | €20.00 | −€3,710.00 | -9.67 |
| North | €3,508.50 | €96.00 | −€3,412.50 | -8.91 |
| South | €3,019.50 | €589.50 | −€2,430.00 | -6.46 |

### Channel

| Member | 2026-01 profit | 2026-02 profit | Profit change | Margin contribution (pp) |
| --- | ---: | ---: | ---: | ---: |
| Marketplace | €6,572.00 | €46.50 | −€6,525.50 | -17.00 |
| Web | €4,163.50 | €414.00 | −€3,749.50 | -9.86 |
| Store | €3,978.00 | €594.50 | −€3,383.50 | -8.94 |

### Segment

| Member | 2026-01 profit | 2026-02 profit | Profit change | Margin contribution (pp) |
| --- | ---: | ---: | ---: | ---: |
| consumer | €11,749.00 | €1,184.00 | −€10,565.00 | -27.78 |
| business | €2,964.50 | −€129.00 | −€3,093.50 | -8.03 |

### Promotion

| Member | 2026-01 profit | 2026-02 profit | Profit change | Margin contribution (pp) |
| --- | ---: | ---: | ---: | ---: |
| No offer | €10,224.00 | €1,528.00 | −€8,696.00 | -22.99 |
| Promoted | €4,489.50 | −€473.00 | −€4,962.50 | -12.82 |

## What if Commercial capped unit discounts?

The 10% ceiling affects 573 sold units. Discounts below the ceiling stay at their observed level. Returned units receive the revised discounted price as a refund. Costs retain the original restocking treatment. The stress case removes the same fraction of affected units, revenue and variable COGS across the affected lines. List prices, product mix within the affected pool, return behavior and other sales stay fixed.

| Comparison-month case | Net revenue | Gross profit | Gross margin | Profit vs observed |
| --- | ---: | ---: | ---: | ---: |
| Observed policy | €41,975.00 | €1,055.00 | 2.51% | — |
| 10% cap · 0% affected volume loss | €43,800.00 | €2,880.00 | 6.58% | €1,825.00 |
| 10% cap · 10% affected volume loss | €40,515.00 | €2,744.80 | 6.77% | €1,689.80 |

## Hypotheses and next decision

- **Procurement.** Inspect the effective cost records and supplier invoices for Synthetic premium kit. The rate comparison quantifies the accounting exposure. Supplier terms, freight and purchasing records would distinguish its causes.

- **Commercial.** A tighter offer may improve contribution per sale while reducing conversion. Randomize eligible accounts between current policy and the ceiling. Compare gross profit per eligible account after the same return window. Track conversion, units and return rates in both arms. Extend only if the profit lift remains positive after pilot costs and the agreed conversion guardrail holds.

- **Operations.** Compare return reasons and product quality within the same product and offer. This dataset records refunds and restocks but lacks reason codes, traffic, pilot assignments and supplier invoices.

## Evidence and limits

PostgreSQL dbt marts, synthetic load `650f374f-2d48-498b-a4a6-0a41e3839a71`. The two cohorts contain 229 and 359 completed order lines after filtering. All financial totals and unit counts are reconciled to the full monthly mart before slicing. Taxes, shipping and overhead are excluded. Discounts and observed refunds follow the original order month. Orders are distinct within each cohort.

Two synthetic months support an accounting comparison. Demand response, future returns, supplier causation and actual savings remain unmeasured. Scenario percentages are assumptions. Currency is rounded to cents for display.
