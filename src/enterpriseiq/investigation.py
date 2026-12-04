"""E4 margin investigation over the trusted synthetic retail marts."""
from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from enterpriseiq.postgres import connect

DIMENSIONS = ("product", "region", "channel", "segment", "promotion")
MONEY = ("gross_sales_cents", "discounts_cents", "refunds_cents",
         "net_revenue_cents", "cogs_cents", "gross_profit_cents")
QUANTITIES = ("sold_quantity", "returned_quantity", "restocked_quantity")


def percent(numerator, denominator):
    if not denominator:
        return None
    return Decimal(numerator) * 100 / Decimal(denominator)


def totals(rows):
    result = {key: sum(row[key] for row in rows) for key in (*MONEY, *QUANTITIES)}
    result.update(lines=len(rows), orders=len({r["order_id"] for r in rows}))
    result["margin_pct"] = percent(result["gross_profit_cents"], result["net_revenue_cents"])
    result["return_pct"] = percent(result["returned_quantity"], result["sold_quantity"])
    result["discount_pct"] = percent(result["discounts_cents"], result["gross_sales_cents"])
    return result


def read_warehouse(baseline, comparison):
    from psycopg.rows import dict_row

    sql = Path(__file__).with_name("sql").joinpath("investigate_margin.sql").read_text()
    with connect() as db, db.cursor(row_factory=dict_row) as cur:
        cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        cur.execute(sql, (baseline, comparison))
        rows = cur.fetchall()
        loads = {r["source_load_id"] for r in rows}
        if len(loads) != 1:
            raise ValueError("Expected a single populated mart load for the requested months")
        cur.execute("SELECT config, synthetic FROM e2_raw.ingestion_runs WHERE load_id=%s", (next(iter(loads)),))
        metadata = cur.fetchone()
        if not metadata or not metadata["synthetic"]:
            raise ValueError("Expected registered synthetic load")
        cur.execute("SELECT * FROM e2_marts.monthly_commercial_performance WHERE period IN (%s,%s)",
                    (baseline, comparison))
        controls = {r["period"]: r for r in cur.fetchall()}
    for row in rows:
        for field in MONEY:
            row[field] = int(row[field])
    return rows, controls, {"load_id": str(next(iter(loads))), "as_of": metadata["config"]["as_of_date"]}


def validate_rows(rows, controls, periods):
    seen = set()
    for r in rows:
        if r["order_item_id"] in seen or r["currency"] != "EUR" or not all(r[k] for k in DIMENSIONS):
            raise ValueError("Duplicate sales line, unsupported currency or unresolved dimension")
        seen.add(r["order_item_id"])
        sold, returned, restocked = (r[k] for k in QUANTITIES)
        price, discount = r["unit_price_cents"], r["unit_discount_cents"]
        if not (0 <= restocked <= returned <= sold and sold > 0 and 0 <= discount <= price):
            raise ValueError("Invalid unit economics")
        gross, discounts = sold * price, sold * discount
        refunds = returned * (price - discount)
        cogs = (sold - restocked) * r["unit_cost_cents"]
        revenue = gross - discounts - refunds
        if tuple(r[k] for k in MONEY) != (gross, discounts, refunds, revenue, cogs, revenue - cogs):
            raise ValueError("Sales line fails gross-to-net or cost reconciliation")
    for period in periods:
        result = totals([r for r in rows if r["period"] == period])
        expected = controls.get(period)
        if not result["lines"] or not expected or any(result[k] != expected[k] for k in (*MONEY, *QUANTITIES[:2])) or result["orders"] != expected["order_count"]:
            raise ValueError(f"{period} does not reconcile to the complete monthly dbt mart")


def cap_scenario(rows, cap_pct, loss_pct):
    """Apply a unit discount ceiling, then stress volume on affected lines only."""
    revenue = Decimal(0)
    cost = Decimal(0)
    affected_units = 0
    for r in rows:
        unit_cap = (Decimal(r["unit_price_cents"]) * cap_pct / 100).quantize(Decimal(1), rounding=ROUND_HALF_UP)
        reduction = max(0, r["unit_discount_cents"] - unit_cap)
        weight = Decimal(1)
        if reduction:
            affected_units += r["sold_quantity"]
            weight -= Decimal(loss_pct) / 100
        # A returned unit is refunded at its revised selling price.
        revenue += weight * (r["net_revenue_cents"] + reduction * (r["sold_quantity"] - r["returned_quantity"]))
        cost += weight * r["cogs_cents"]
    profit = revenue - cost
    return {"loss_pct": loss_pct, "affected_units": affected_units, "net_revenue_cents": revenue,
            "gross_profit_cents": profit, "margin_pct": percent(profit, revenue),
            "uplift_cents": profit - sum(r["gross_profit_cents"] for r in rows)}


def cost_at_baseline_rates(baseline, comparison):
    """Reprice current recognized units only where the baseline product rate is unambiguous."""
    rates = defaultdict(set)
    for row in baseline:
        rates[row["product"]].add(row["unit_cost_cents"])
    repriced = 0
    for row in comparison:
        observed = rates[row["product"]]
        if len(observed) != 1:
            return None
        recognized = row["sold_quantity"] - row["restocked_quantity"]
        repriced += recognized * next(iter(observed))
    return repriced


def investigate(rows, controls, baseline, comparison, filters, cap_pct, loss_pct):
    periods = (baseline, comparison)
    if any(date.fromisoformat(p + "-01").isoformat()[:7] != p for p in periods) or baseline >= comparison:
        raise ValueError("Choose two ordered, distinct months in YYYY-MM format")
    if not (0 <= cap_pct <= 100 and 0 <= loss_pct <= 100) or not set(filters) <= set(DIMENSIONS):
        raise ValueError("Invalid dimension or scenario percentage (expected 0–100)")
    validate_rows(rows, controls, periods)
    cohorts = [[r for r in rows if r["period"] == p and all(r[k] == v for k, v in filters.items())] for p in periods]
    history = [totals(rs) for rs in cohorts]
    if any(not t["net_revenue_cents"] for t in history):
        raise ValueError("Both selected cohorts need positive net revenue for margin comparison")
    base, current = history
    bridge = {k: (current[k] - base[k]) * (1 if k == "gross_sales_cents" else -1)
              for k in ("gross_sales_cents", "discounts_cents", "refunds_cents", "cogs_cents")}
    if sum(bridge.values()) != current["gross_profit_cents"] - base["gross_profit_cents"]:
        raise ValueError("Accounting bridge does not tie to profit movement")
    drilldowns = {}
    for dimension in DIMENSIONS:
        groups = [defaultdict(list), defaultdict(list)]
        for idx, cohort in enumerate(cohorts):
            for row in cohort:
                groups[idx][row[dimension]].append(row)
        members = []
        for label in sorted(groups[0].keys() | groups[1].keys()):
            a, b = (totals(g[label]) for g in groups)
            delta = b["gross_profit_cents"] - a["gross_profit_cents"]
            pp = percent(b["gross_profit_cents"], current["net_revenue_cents"]) - percent(a["gross_profit_cents"], base["net_revenue_cents"])
            members.append({"member": label, "baseline": a, "comparison": b, "profit_delta_cents": delta, "margin_contribution_pp": pp})
        if sum(m["profit_delta_cents"] for m in members) != sum(bridge.values()):
            raise ValueError(f"{dimension} does not reconcile")
        drilldowns[dimension] = sorted(members, key=lambda x: (x["profit_delta_cents"], x["member"]))
    return {"baseline": base, "comparison": current, "bridge": bridge, "drilldowns": drilldowns,
            "repriced_cogs": cost_at_baseline_rates(*cohorts),
            "cap_pct": cap_pct, "scenarios": [cap_scenario(cohorts[1], cap_pct, loss) for loss in (0, loss_pct)]}
