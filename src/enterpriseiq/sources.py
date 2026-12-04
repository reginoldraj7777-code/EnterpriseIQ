"""Deterministic synthetic source generator; no external data or credentials."""

import csv
from dataclasses import asdict
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path
import random

from enterpriseiq.contracts import Config, SCHEMA, rate_amount

Rows = dict[str, list[dict]]


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_sources(destination: Path, tables: Rows) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for table, fields in SCHEMA.items():
        with (destination / f"{table}.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(fields), lineterminator="\n")
            writer.writeheader()
            writer.writerows(tables[table])


def source_hashes(source: Path, *, tolerate_unreadable: bool = False) -> dict[str, str]:
    """Hash readable inputs; rejected batches may contain unreadable source paths."""
    hashes = {}
    for table in SCHEMA:
        path = source / f"{table}.csv"
        if not path.exists():
            continue
        try:
            hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            if not tolerate_unreadable:
                raise
    return hashes


def generate(destination: Path, config: Config) -> Rows:
    rng = random.Random(config.seed)
    tables: Rows = {table: [] for table in SCHEMA}
    tables["regions"] = [{"region_id": f"R{i}", "region_name": name}
                          for i, name in enumerate(("North", "South", "East", "West"), 1)]
    tables["channels"] = [{"channel_id": f"CH{i}", "channel_name": name}
                           for i, name in enumerate(("Web", "Store", "Marketplace"), 1)]
    tables["customers"] = [
        {"customer_id": f"C{i:03}", "region_id": f"R{(i % 4) + 1}",
         "segment": "business" if i % 5 == 0 else "consumer", "created_on": "2025-12-01"}
        for i in range(1, 61)
    ]
    tables["products"] = [
        {"product_id": "P1", "product_name": "Synthetic premium kit", "category": "Premium", "list_price_cents": 10000},
        {"product_id": "P2", "product_name": "Synthetic everyday kit", "category": "Everyday", "list_price_cents": 5000},
    ]
    for month, costs in ((1, (6000, 3200)), (2, (8200, 4400))):
        end = "2026-01-31" if month == 1 else "2026-02-28"
        for p, cost in enumerate(costs, 1):
            tables["product_costs"].append({"cost_id": f"PC{month}{p}", "product_id": f"P{p}",
                "valid_from": f"2026-0{month}-01", "valid_to": end, "unit_cost_cents": cost})
        tables["promotions"].append({"promotion_id": f"PROMO{month}", "promotion_name": f"Synthetic month {month} offer",
            "valid_from": f"2026-0{month}-01", "valid_to": end, "discount_bps": 500 if month == 1 else 1500})
    for month, count in ((1, config.baseline_orders), (2, config.comparison_orders)):
        for _ in range(count):
            order_id = f"O{len(tables['orders']) + 1:05}"
            ordered_on = date(2026, month, rng.randint(1, 28))
            customer = rng.choice(tables["customers"])
            cancelled = rng.random() < 0.04
            order = {"order_id": order_id, "customer_id": customer["customer_id"],
                "region_id": customer["region_id"], "channel_id": rng.choice(tables["channels"])["channel_id"],
                "ordered_on": ordered_on.isoformat(), "status": "cancelled" if cancelled else "completed",
                "currency": config.currency, "tax_cents": 0, "shipping_cents": 0 if cancelled else 490}
            net = 0
            for _ in range(rng.randint(1, 3)):
                product = tables["products"][0 if rng.random() < (0.7 if month == 1 else 0.35) else 1]
                promo = rng.random() < (0.35 if month == 1 else 0.8)
                quantity = rng.randint(1, 3)
                price = product["list_price_cents"]
                discount = rate_amount(price, 500 if month == 1 else 1500) if promo else 0
                item = {"order_item_id": f"L{len(tables['order_items']) + 1:05}", "order_id": order_id,
                    "product_id": product["product_id"], "cost_id": f"PC{month}{product['product_id'][1:]}",
                    "promotion_id": f"PROMO{month}" if promo else None, "quantity": quantity,
                    "unit_price_cents": price, "unit_discount_cents": discount}
                tables["order_items"].append(item)
                if not cancelled:
                    net += quantity * (price - discount)
                    order["tax_cents"] += quantity * rate_amount(price - discount, config.tax_bps)
                    if rng.random() < (0.03 if month == 1 else 0.12):
                        returned_on = ordered_on + timedelta(days=rng.randint(3, 9))
                        tables["returns"].append({"return_id": f"RT{len(tables['returns']) + 1:04}",
                            "order_item_id": item["order_item_id"], "returned_on": returned_on.isoformat(),
                            "refunded_on": (returned_on + timedelta(days=1)).isoformat(), "quantity": 1,
                            "refund_cents": price - discount, "refund_tax_cents": rate_amount(price - discount, config.tax_bps),
                            "restocked": int(rng.random() < 0.8)})
            tables["orders"].append(order)
            if not cancelled:
                total = net + order["tax_cents"] + order["shipping_cents"]
                # Some orders have two captures: downstream joins must not multiply line revenue.
                amounts = [total // 2, total - total // 2] if rng.random() < 0.25 else [total]
                for amount in amounts:
                    tables["payments"].append({"payment_id": f"PAY{len(tables['payments']) + 1:05}",
                        "order_id": order_id, "paid_on": (ordered_on + timedelta(days=1)).isoformat(), "amount_cents": amount})
    write_sources(destination, tables)
    write_json(destination / "manifest.json", {"synthetic": True, "generator_version": "0.1.0",
        "config": asdict(config), "sha256": source_hashes(destination),
        "provenance": "EnterpriseIQ local generator; no real people, companies or transactions"})
    return tables
