"""Execute SQL KPIs and reconcile against independently accumulated source rows."""

from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from importlib.resources import files
import sqlite3

from enterpriseiq.sources import Rows


def percentage(numerator: int, denominator: int) -> str | None:
    if denominator == 0:
        return None
    return str((Decimal(numerator) * 100 / Decimal(denominator)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP))


def sql_metrics(connection: sqlite3.Connection) -> list[dict]:
    connection.row_factory = sqlite3.Row
    rows = [dict(row) for row in connection.execute(files("enterpriseiq").joinpath("sql/kpis.sql").read_text(encoding="utf-8"))]
    for row in rows:
        row["gross_margin_pct"] = percentage(row["gross_profit_cents"], row["net_revenue_cents"])
    return rows


def source_metrics(tables: Rows) -> list[dict]:
    """Independent Python source reconciliation, including refunds as separate movements."""
    orders = {row["order_id"]: row for row in tables["orders"]}
    costs = {row["cost_id"]: row["unit_cost_cents"] for row in tables["product_costs"]}
    items = {row["order_item_id"]: row for row in tables["order_items"]}
    periods: dict[str, dict[str, int]] = defaultdict(lambda: dict.fromkeys(
        ("sold_quantity", "returned_quantity", "gross_sales_cents", "discounts_cents", "refunds_cents", "cogs_cents"), 0))
    for item in tables["order_items"]:
        order = orders[item["order_id"]]
        if order["status"] == "cancelled":
            continue
        period = periods[order["ordered_on"][:7]]
        period["sold_quantity"] += item["quantity"]
        period["gross_sales_cents"] += item["quantity"] * item["unit_price_cents"]
        period["discounts_cents"] += item["quantity"] * item["unit_discount_cents"]
        period["cogs_cents"] += item["quantity"] * costs[item["cost_id"]]
    for refund in tables["returns"]:
        item = items[refund["order_item_id"]]
        order = orders[item["order_id"]]
        if order["status"] == "cancelled":
            continue
        period = periods[order["ordered_on"][:7]]
        period["returned_quantity"] += refund["quantity"]
        period["refunds_cents"] += refund["refund_cents"]
        if refund["restocked"]:
            period["cogs_cents"] -= refund["quantity"] * costs[item["cost_id"]]
    output = []
    for month, values in sorted(periods.items()):
        values["net_revenue_cents"] = values["gross_sales_cents"] - values["discounts_cents"] - values["refunds_cents"]
        values["gross_profit_cents"] = values["net_revenue_cents"] - values["cogs_cents"]
        output.append({"period": month, **values,
                       "gross_margin_pct": percentage(values["gross_profit_cents"], values["net_revenue_cents"])})
    return output
