"""Fail-closed CSV contract validation with traceable row-level findings."""

from collections import defaultdict
import csv
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
import re

from enterpriseiq.contracts import Config, SCHEMA, rate_amount
from enterpriseiq.sources import Rows, source_hashes, write_json


@dataclass(frozen=True)
class Issue:
    table: str
    row: int | None
    code: str
    message: str
    record: dict | None = None


@dataclass
class ValidationResult:
    tables: Rows = field(default_factory=dict)
    issues: list[Issue] = field(default_factory=list)
    input_counts: dict[str, int] = field(default_factory=dict)

    @property
    def valid(self) -> bool:
        return not self.issues

    def add(self, table: str, row: int | None, code: str, message: str, record: dict | None = None) -> None:
        self.issues.append(Issue(table, row, code, message, record))


def validate(source: Path, config: Config) -> ValidationResult:
    result = ValidationResult()
    cutoff = date.fromisoformat(config.as_of_date)
    for table, fields in SCHEMA.items():
        result.tables[table] = []
        result.input_counts[table] = 0
        try:
            with (source / f"{table}.csv").open(encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle, strict=True)
                if reader.fieldnames is None or len(reader.fieldnames) != len(set(reader.fieldnames)) or set(reader.fieldnames) != set(fields):
                    result.add(table, 1, "columns", f"Expected exactly these unique columns: {', '.join(fields)}")
                    continue
                seen: set[str] = set()
                primary_key = next(iter(fields))
                for row_number, raw in enumerate(reader, 2):
                    result.input_counts[table] += 1
                    record: dict = {}
                    if None in raw or any(value is None for value in raw.values()):
                        result.add(table, row_number, "row_shape", "Column count differs from header")
                        continue
                    for name, spec in fields.items():
                        value = raw[name].strip()
                        if not value:
                            record[name] = None
                            if not spec.nullable:
                                result.add(table, row_number, "missing", f"{name} is mandatory", raw)
                            continue
                        try:
                            if spec.kind == "int":
                                if not re.fullmatch(r"-?\d+", value, flags=re.ASCII):
                                    raise ValueError("expected an integer, not a decimal or non-finite value")
                                parsed = int(value)
                                if abs(parsed) > 10**12 or (spec.minimum is not None and parsed < spec.minimum):
                                    raise ValueError(f"outside allowed range [{spec.minimum}, 1000000000000]")
                                record[name] = parsed
                            elif spec.kind == "date":
                                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value, flags=re.ASCII):
                                    raise ValueError("expected YYYY-MM-DD")
                                parsed_date = date.fromisoformat(value)
                                if not date(2000, 1, 1) <= parsed_date <= cutoff:
                                    raise ValueError(f"date must be between 2000-01-01 and {cutoff}")
                                record[name] = value
                            else:
                                record[name] = value
                            if spec.choices and value not in spec.choices:
                                raise ValueError(f"expected one of {spec.choices}")
                        except ValueError as exc:
                            result.add(table, row_number, "type_or_value", f"{name}: {exc}", raw)
                    identifier = raw[primary_key].strip()
                    if identifier in seen:
                        result.add(table, row_number, "duplicate", f"Duplicate {primary_key}: {identifier}", raw)
                    seen.add(identifier)
                    result.tables[table].append(record)
        except (OSError, UnicodeError, csv.Error) as exc:
            result.add(table, None, "source_read", f"Cannot read source: {exc}")
    # Require core entities. A valid extract may legitimately contain no returns or promotions.
    for table in SCHEMA.keys() - {"returns", "promotions"}:
        if not result.input_counts[table]:
            result.add(table, None, "empty_table", "Core source must contain records")
    if not result.valid:
        return result
    indexes = {table: {row[next(iter(SCHEMA[table]))]: row for row in rows}
               for table, rows in result.tables.items()}
    for table, fields in SCHEMA.items():
        for number, row in enumerate(result.tables[table], 2):
            for name, spec in fields.items():
                if spec.reference and row[name] is not None and row[name] not in indexes[spec.reference]:
                    result.add(table, number, "foreign_key", f"{name}={row[name]} has no parent in {spec.reference}", row)
    if result.valid:
        _business_rules(result, indexes, config)
    return result


def _business_rules(result: ValidationResult, idx: dict[str, dict], config: Config) -> None:
    def require(condition: bool, table: str, number: int, code: str, message: str, row: dict) -> None:
        if not condition:
            result.add(table, number, code, message, row)

    for table in ("product_costs", "promotions"):
        for number, row in enumerate(result.tables[table], 2):
            require(row["valid_from"] <= row["valid_to"], table, number, "date_sequence", "valid_from must not exceed valid_to", row)
            if table == "promotions":
                require(row["discount_bps"] <= 10000, table, number, "discount", "Promotion cannot exceed 100%", row)
    cost_windows: dict[str, list[dict]] = defaultdict(list)
    for number, row in enumerate(result.tables["product_costs"], 2):
        for previous in cost_windows[row["product_id"]]:
            require(row["valid_from"] > previous["valid_to"] or row["valid_to"] < previous["valid_from"],
                    "product_costs", number, "overlapping_cost", "Product cost validity periods overlap", row)
        cost_windows[row["product_id"]].append(row)

    order_net: dict[str, int] = defaultdict(int)
    order_tax: dict[str, int] = defaultdict(int)
    line_counts: dict[str, int] = defaultdict(int)
    for number, row in enumerate(result.tables["order_items"], 2):
        order = idx["orders"][row["order_id"]]
        cost = idx["product_costs"][row["cost_id"]]
        price, discount, quantity = row["unit_price_cents"], row["unit_discount_cents"], row["quantity"]
        require(discount <= price, "order_items", number, "discount", "Unit discount exceeds price", row)
        require(cost["product_id"] == row["product_id"] and cost["valid_from"] <= order["ordered_on"] <= cost["valid_to"],
                "order_items", number, "cost_match", "Cost must match product and order date", row)
        expected_discount = 0
        if row["promotion_id"] is not None:
            promotion = idx["promotions"][row["promotion_id"]]
            expected_discount = rate_amount(price, promotion["discount_bps"])
            require(promotion["valid_from"] <= order["ordered_on"] <= promotion["valid_to"],
                    "order_items", number, "promotion_date", "Promotion is not active on order date", row)
        require(discount == expected_discount, "order_items", number, "promotion_amount", "Discount does not match promotion (or zero without one)", row)
        order_net[row["order_id"]] += quantity * (price - discount)
        order_tax[row["order_id"]] += quantity * rate_amount(price - discount, config.tax_bps)
        line_counts[row["order_id"]] += 1

    paid: dict[str, int] = defaultdict(int)
    for number, row in enumerate(result.tables["payments"], 2):
        order = idx["orders"][row["order_id"]]
        require(order["status"] == "completed", "payments", number, "cancelled_activity", "Cancelled orders cannot have captures", row)
        require(row["paid_on"] >= order["ordered_on"], "payments", number, "date_sequence", "Payment precedes order", row)
        paid[row["order_id"]] += row["amount_cents"]
    for number, row in enumerate(result.tables["orders"], 2):
        order_id = row["order_id"]
        require(row["ordered_on"] >= idx["customers"][row["customer_id"]]["created_on"],
                "orders", number, "date_sequence", "Order precedes customer creation", row)
        require(line_counts[order_id] > 0, "orders", number, "empty_order", "Order must have at least one item", row)
        expected_tax = order_tax[order_id] if row["status"] == "completed" else 0
        require(row["tax_cents"] == expected_tax, "orders", number, "tax_reconciliation", "Order tax differs from per-unit tax total", row)
        expected_capture = order_net[order_id] + row["tax_cents"] + row["shipping_cents"] if row["status"] == "completed" else 0
        require(paid[order_id] == expected_capture, "orders", number, "payment_reconciliation", f"Captured {paid[order_id]} cents; expected {expected_capture}", row)
        require(row["status"] != "cancelled" or row["shipping_cents"] == 0, "orders", number, "cancelled_activity", "Cancelled order has shipping charges", row)

    returned: dict[str, int] = defaultdict(int)
    for number, row in enumerate(result.tables["returns"], 2):
        item = idx["order_items"][row["order_item_id"]]
        order = idx["orders"][item["order_id"]]
        require(order["status"] == "completed", "returns", number, "cancelled_activity", "Cancelled orders cannot have returns", row)
        require(order["ordered_on"] <= row["returned_on"] <= row["refunded_on"], "returns", number, "date_sequence", "Expected order <= return <= refund date", row)
        unit_net = item["unit_price_cents"] - item["unit_discount_cents"]
        require(row["refund_cents"] == row["quantity"] * unit_net and row["refund_tax_cents"] == row["quantity"] * rate_amount(unit_net, config.tax_bps),
                "returns", number, "refund_reconciliation", "Refund must equal returned units at discounted price, with separate tax", row)
        returned[row["order_item_id"]] += row["quantity"]
        require(returned[row["order_item_id"]] <= item["quantity"], "returns", number, "return_quantity", "Cumulative returned quantity exceeds purchased quantity", row)


def write_quality_report(result: ValidationResult, source: Path, destination: Path, config: Config) -> None:
    payload = {"status": "PASS" if result.valid else "REJECTED", "synthetic": True,
        "as_of_date": config.as_of_date, "policy": "Reject entire invalid batch; preserve previous database",
        "input_counts": result.input_counts, "accepted_counts": result.input_counts if result.valid else {table: 0 for table in SCHEMA},
        "issue_count": len(result.issues), "issues": [asdict(issue) for issue in result.issues],
        "source_sha256": source_hashes(source, tolerate_unreadable=not result.valid)}
    write_json(destination / "data_quality.json", payload)
    lines = ["# EnterpriseIQ E1 data quality — SYNTHETIC", "", f"Status: **{payload['status']}**",
        f"As of: {config.as_of_date}. Issues: {len(result.issues)}.", "",
        "Policy: reject the whole batch on any error; no partial business totals are published.", "",
        "| Table | Input rows | Accepted rows |", "|---|---:|---:|"]
    lines.extend(f"| {table} | {count} | {payload['accepted_counts'][table]} |" for table, count in result.input_counts.items())
    lines.extend(["", "## Findings", ""])
    lines.extend(f"- {issue.table}, CSV row {issue.row}: **{issue.code}** — {issue.message}" for issue in result.issues)
    if result.valid:
        lines.append("No contract, key, relationship, temporal, quantity or financial reconciliation errors detected.")
    lines.extend(["", "CSV row numbers include the header (first data row = 2). Detailed records and input hashes are in data_quality.json."])
    (destination / "data_quality.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
