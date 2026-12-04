"""Run with python -m enterpriseiq.decision_report from an E2 environment."""
import argparse
from decimal import Decimal, ROUND_HALF_UP
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from enterpriseiq.investigation import DIMENSIONS, investigate, percent, read_warehouse


def number(value):
    return f"{Decimal(value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):,.2f}"


def eur(cents):
    sign = "−" if cents < 0 else ""
    return sign + "€" + number(abs(Decimal(cents)) / 100)


def rate(value):
    return "—" if value is None else number(value) + "%"


def table(headers, rows):
    def line(cells):
        return "| " + " | ".join(str(c).replace("|", "\\|").replace("\n", " ") for c in cells) + " |"
    return "\n".join([line(headers), line(["---"] + ["---:"] * (len(headers) - 1)), *(line(row) for row in rows)])


def render(result, baseline, comparison, filters, source):
    a, b = result["baseline"], result["comparison"]
    first, stress = result["scenarios"]
    products = result["drilldowns"]["product"]
    focus = products[0]
    scope = ", ".join(f"{key} = {value}" for key, value in filters.items()) or "All completed sales"
    cap = result["cap_pct"]
    change = b["gross_profit_cents"] - a["gross_profit_cents"]
    margin_change = b["margin_pct"] - a["margin_pct"]
    recommendation = "Keep the existing promotion policy for this slice. The chosen cap changes no observed selling price."
    if first["affected_units"]:
        if stress["uplift_cents"] > 0:
            recommendation = (f"Test a {cap}% discount ceiling against the current offer on eligible orders. "
                              "Start with a limited pilot and review conversion before extending it.")
        else:
            recommendation = ("Retain the current offer while Commercial measures demand sensitivity. "
                              "The stressed ceiling fails to improve gross profit.")
    sections = [
        "# Margin investigation · Commercial decision brief",
        f"**Synthetic retail data** · {baseline} to {comparison} · {scope} · EUR · Returns observed through {source['as_of']}",
        "## Decision for Finance and Commercial",
        f"Net revenue moved from **{eur(a['net_revenue_cents'])} to {eur(b['net_revenue_cents'])}** "
        f"({rate(percent(b['net_revenue_cents'] - a['net_revenue_cents'], a['net_revenue_cents']))} change). "
        f"Gross profit changed by **{eur(change)}** and gross margin moved **{number(margin_change)} percentage points**. "
        f"{focus['member']} recorded the lowest product profit movement ({eur(focus['profit_delta_cents'])}). "
        f"Its share of units moved from {rate(percent(focus['baseline']['sold_quantity'], a['sold_quantity']))} "
        f"to {rate(percent(focus['comparison']['sold_quantity'], b['sold_quantity']))}.",
        f"Finance should first review effective unit costs with Procurement. {recommendation}",
        "## What changed",
        table(["Observed metric", baseline, comparison], [
            ("Completed orders", a["orders"], b["orders"]), ("Units sold", a["sold_quantity"], b["sold_quantity"]),
            ("Net revenue", eur(a["net_revenue_cents"]), eur(b["net_revenue_cents"])),
            ("Gross profit", eur(a["gross_profit_cents"]), eur(b["gross_profit_cents"])),
            ("Gross margin", rate(a["margin_pct"]), rate(b["margin_pct"])),
            ("Discounts / gross sales", rate(a["discount_pct"]), rate(b["discount_pct"])),
            ("Units returned / units sold", rate(a["return_pct"]), rate(b["return_pct"])),
        ]),
        "### Gross profit bridge",
    ]
    balance = a["gross_profit_cents"]
    bridge = [("Opening gross profit", "—", eur(balance))]
    for label, key in [("Gross sales", "gross_sales_cents"), ("Discounts", "discounts_cents"),
                       ("Merchandise refunds", "refunds_cents"), ("Cost of goods sold", "cogs_cents")]:
        effect = result["bridge"][key]
        balance += effect
        bridge.append((label, eur(effect), eur(balance)))
    bridge.append(("Closing gross profit", "—", eur(balance)))
    sections.append(table(["Accounting movement", "Profit effect", "Running profit"], bridge))
    repriced = result["repriced_cogs"]
    if repriced is None:
        sections.append("Unit-cost attribution is unavailable because a comparison product lacks a single observed baseline cost.")
    else:
        sections.append(f"**Cost diagnostic.** Applying the baseline unit cost of each product to current sold units less restocks "
                        f"gives COGS of {eur(repriced)}. Compared with baseline, changes in quantities and mix account for "
                        f"{eur(repriced - a['cogs_cents'])} of the COGS movement. Applying the observed current unit rates adds "
                        f"{eur(b['cogs_cents'] - repriced)}. These two components reconcile to the COGS change in the bridge.")
    sections += ["## Where profit moved",
                 "Read each dimension independently. Each view reconciles to the same profit change. "
                 "For each month, divide a member’s profit by the whole selected cohort’s net revenue. "
                 "The pp column shows the difference between those two percentages. "
                 "Each dimension’s unrounded pp contributions sum to the overall margin change."]
    for dimension, members in result["drilldowns"].items():
        sections += ["### " + dimension.capitalize(),
                     table(["Member", f"{baseline} profit", f"{comparison} profit", "Profit change", "Margin contribution (pp)"],
                           ((m["member"], eur(m["baseline"]["gross_profit_cents"]), eur(m["comparison"]["gross_profit_cents"]),
                             eur(m["profit_delta_cents"]), number(m["margin_contribution_pp"])) for m in members))]
    sections += ["## What if Commercial capped unit discounts?",
                 f"The {cap}% ceiling affects {first['affected_units']} sold units. Discounts below the ceiling stay at their "
                 "observed level. Returned units receive the revised discounted price as a refund. Costs retain the original "
                 "restocking treatment. The stress case removes the same fraction of affected units, revenue and variable COGS "
                 "across the affected lines. List prices, product mix within the affected pool, return behavior and other sales stay fixed.",
                 table(["Comparison-month case", "Net revenue", "Gross profit", "Gross margin", "Profit vs observed"],
                       [("Observed policy", eur(b["net_revenue_cents"]), eur(b["gross_profit_cents"]), rate(b["margin_pct"]), "—")] +
                       [(f"{cap}% cap · {s['loss_pct']}% affected volume loss", eur(s["net_revenue_cents"]),
                         eur(s["gross_profit_cents"]), rate(s["margin_pct"]), eur(s["uplift_cents"])) for s in result["scenarios"]]),
                 "## Hypotheses and next decision",
                 f"- **Procurement.** Inspect the effective cost records and supplier invoices for {focus['member']}. "
                 "The rate comparison quantifies the accounting exposure. Supplier terms, freight and purchasing records would distinguish its causes.",
                 "- **Commercial.** A tighter offer may improve contribution per sale while reducing conversion. "
                 "Randomize eligible accounts between current policy and the ceiling. Compare gross profit per eligible account "
                 "after the same return window. Track conversion, units and return rates in both arms. Extend only if the profit lift "
                 "remains positive after pilot costs and the agreed conversion guardrail holds.",
                 "- **Operations.** Compare return reasons and product quality within the same product and offer. "
                 "This dataset records refunds and restocks but lacks reason codes, traffic, pilot assignments and supplier invoices.",
                 "## Evidence and limits",
                 f"PostgreSQL dbt marts, synthetic load `{source['load_id']}`. The two cohorts contain "
                 f"{a['lines']} and {b['lines']} completed order lines after filtering. All financial totals and unit counts "
                 "are reconciled to the full monthly mart before slicing. Taxes, shipping and overhead are excluded. "
                 "Discounts and observed refunds follow the original order month. Orders are distinct within each cohort.",
                 "Two synthetic months support an accounting comparison. Demand response, future returns, supplier causation and actual savings "
                 "remain unmeasured. Scenario percentages are assumptions. Currency is rounded to cents for display."]
    return "\n\n".join(sections) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Investigate a change in gross margin using the existing E2 warehouse.")
    parser.add_argument("--baseline", default="2026-01")
    parser.add_argument("--comparison", default="2026-02")
    for dimension in DIMENSIONS:
        parser.add_argument("--" + dimension, help=f"Exact {dimension} label, applied to both months")
    parser.add_argument("--cap-pct", type=int, default=10, help="Maximum discount as %% of unit price")
    parser.add_argument("--loss-pct", type=int, default=10, help="Assumed %% volume loss on affected lines in the stress case")
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/e4"))
    args = parser.parse_args(argv)
    filters = {k: getattr(args, k) for k in DIMENSIONS if getattr(args, k) is not None}
    try:
        rows, controls, source = read_warehouse(args.baseline, args.comparison)
        result = investigate(rows, controls, args.baseline, args.comparison, filters, args.cap_pct, args.loss_pct)
    except (ValueError, RuntimeError) as error:
        parser.exit(2, f"Investigation stopped: {error}\n")
    report = render(result, args.baseline, args.comparison, filters, source)
    destination = args.output_dir / "decision_report.md"
    destination.parent.mkdir(exist_ok=True, parents=True)
    with NamedTemporaryFile(dir=destination.parent, delete=False) as tmp:
        tmp.write(report.encode("utf-8"))
    try:
        os.replace(tmp.name, destination)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    print(destination)


if __name__ == "__main__":
    main()
