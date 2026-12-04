"""Check the released synthetic case against E2/E3 evidence and independent scenario SQL."""
import hashlib
import json
from decimal import Decimal
from pathlib import Path

from enterpriseiq.decision_report import render
from enterpriseiq.investigation import investigate, read_warehouse
from enterpriseiq.postgres import connect

ROOT = Path(__file__).resolve().parents[1]
PERIODS = ("2026-01", "2026-02")


def require(equal, check):
    if not equal:
        raise ValueError(f"E4 acceptance failed: {check}")


def main():
    directory = ROOT / "reports/e4"
    source = json.loads((ROOT / "reports/e2/reconciliation.json").read_bytes())
    dax = json.loads((ROOT / "reports/e3/visual_dax_results.json").read_bytes(), parse_float=Decimal)
    lines, controls, metadata = read_warehouse(*PERIODS)
    require(source["status"] == "PASS" and source["load_id"] == metadata["load_id"], "released load lineage")
    result = investigate(lines, controls, *PERIODS, {}, 10, 10)
    for expected in source["layers"]["source_python"]:
        period = expected["period"]
        actual = result["baseline" if period == PERIODS[0] else "comparison"]
        for field in ("gross_sales_cents", "net_revenue_cents", "cogs_cents", "gross_profit_cents"):
            require(actual[field] == expected[field], f"{period} {field}")
        require(actual["margin_pct"].quantize(Decimal(".000001")) == Decimal(expected["gross_margin_pct"]), "margin")
    amounts = [result["baseline"]["gross_profit_cents"], *result["bridge"].values(), result["comparison"]["gross_profit_cents"]]
    require(amounts == [row["[Amount EUR]"] * 100 for row in dax["query03_4"]], "Desktop profit bridge")
    sliced = investigate(lines, controls, *PERIODS, {"region":"North", "channel":"Web"}, 10, 10)
    for period, key in zip(PERIODS, ("baseline", "comparison")):
        expected = next(row for row in dax["slicer"] if row["Date[YearMonth]"] == period)
        actual = sliced[key]
        require((actual["net_revenue_cents"], actual["gross_profit_cents"], actual["orders"]) ==
                (100 * expected["[Revenue]"], 100 * expected["[Profit]"], expected["[Orders]"]), "Desktop North + Web")
    # Independent gross-to-net calculation using the selling price received on retained units.
    with connect() as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        check = db.execute("""
            WITH capped AS (
                SELECT (sold_quantity - returned_quantity) *
                         (unit_price_cents - least(unit_discount_cents,round(unit_price_cents * 0.10))) AS net,
                       (sold_quantity - restocked_quantity) * unit_cost_cents AS cost,
                       CASE WHEN unit_discount_cents > round(unit_price_cents * 0.10)
                            THEN 0.90 ELSE 1 END AS weight
                FROM e2_marts.fct_sales WHERE period = %s AND source_load_id = %s
            )
            SELECT sum(net), sum(net-cost), sum(net*weight), sum((net-cost)*weight) FROM capped
        """, (PERIODS[1], metadata["load_id"])).fetchone()
    projected = tuple(s[key] for s in result["scenarios"] for key in ("net_revenue_cents", "gross_profit_cents"))
    require(projected == check, "independent discount scenario SQL")
    generated = render(result, *PERIODS, {}, metadata).encode()
    report = directory / "decision_report.md"
    require(generated == report.read_text(encoding="utf-8").encode(), "released decision report reproduction")
    evidence = {"status":"PASS", "synthetic":True, **metadata, "periods":PERIODS, "completed_lines":len(lines),
                "checks":["E2 source financials for both months", "E3 six-stage DAX bridge",
                          "North + Web revenue, profit and orders against Desktop DAX for both months",
                          "independent PostgreSQL scenario revenue and profit for both assumptions",
                          "reproduced released management report"],
                "scenario_gross_profit_cents":[int(s["gross_profit_cents"]) for s in result["scenarios"]],
                "report_sha256_lf": hashlib.sha256(generated).hexdigest()}
    (directory / "acceptance.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
