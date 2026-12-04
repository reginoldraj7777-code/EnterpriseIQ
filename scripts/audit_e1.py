"""Independent CSV arithmetic and artifact/Git audit; no application metric imports."""

import csv
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import xml.etree.ElementTree as ET


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    a, b = root / "artifacts/audit/run_a", root / "artifacts/audit/run_b"
    load = lambda name: list(csv.DictReader((a / "source" / f"{name}.csv").open(encoding="utf-8", newline="")))
    tables = {path.stem: load(path.stem) for path in sorted((a / "source").glob("*.csv"))}
    orders = {r["order_id"]: r for r in tables["orders"]}
    costs = {r["cost_id"]: int(r["unit_cost_cents"]) for r in tables["product_costs"]}
    expected = json.loads((a / "kpis.json").read_text())["periods"]
    calculated = []
    for published in expected:
        month = published["period"]
        lines = [r for r in tables["order_items"] if orders[r["order_id"]]["status"] == "completed" and orders[r["order_id"]]["ordered_on"].startswith(month)]
        gross = discount = cogs = refunds = 0
        for line in lines:
            q, p, d = (int(line[k]) for k in ("quantity", "unit_price_cents", "unit_discount_cents"))
            gross += q * p
            discount += q * d
            cogs += q * costs[line["cost_id"]]
            returned = 0
            for event in tables["returns"]:
                if event["order_item_id"] != line["order_item_id"]:
                    continue
                rq = int(event["quantity"])
                returned += rq
                assert int(event["refund_cents"]) == rq * (p - d)
                assert int(event["refund_tax_cents"]) == rq * ((19 * (p - d) + 50) // 100)
                refunds += int(event["refund_cents"])
                if event["restocked"] == "1":
                    cogs -= rq * costs[line["cost_id"]]
            assert returned <= q
        net = gross - discount - refunds
        profit = net - cogs
        margin = str((Decimal(profit) / Decimal(net) * 100).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)) if net else None
        row = dict(period=month, gross_sales_cents=gross, discounts_cents=discount, refunds_cents=refunds,
                   net_revenue_cents=net, cogs_cents=cogs, gross_profit_cents=profit, gross_margin_pct=margin)
        assert all(published[key] == value for key, value in row.items())
        calculated.append(row)
    with sqlite3.connect(a / "enterpriseiq.sqlite") as db:
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        for table, source in tables.items():
            cursor = db.execute(f'SELECT * FROM "{table}"')
            names = [d[0] for d in cursor.description]
            stored = [{k: "" if v is None else str(v) for k, v in zip(names, row)} for row in cursor]
            assert stored == source, table
    relative_outputs = [p.relative_to(a) for p in a.rglob("*") if p.is_file()]
    identical = {str(p).replace("\\", "/"): (a / p).read_bytes() == (b / p).read_bytes() for p in relative_outputs}
    assert all(identical.values())
    candidates = subprocess.check_output(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=root, text=True).splitlines()
    inventory = []
    suspicious = []
    for name in candidates:
        if name == "reports/evidence/audit-results.json":
            continue  # This audit result cannot include its own final content hash.
        path = root / name
        data = path.read_bytes()
        text = data.decode("utf-8-sig")
        if path.suffix == ".json":
            json.loads(text)
        if path.suffix == ".xml":
            ET.fromstring(text)
        if re.search(r"-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----|\bsk-proj-[A-Za-z0-9_-]{20,}|\bghp_[A-Za-z0-9]{30,}", text):
            suspicious.append(name)
        inventory.append({"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    assert not suspicious
    assert not subprocess.check_output(["git", "diff", "--cached", "--name-only"], cwd=root, text=True).strip()
    ignore_paths = [".venv/", "artifacts/", ".env", ".env.local", "example.sqlite", "src/enterpriseiq/__pycache__/x.pyc"]
    ignored = subprocess.run(["git", "check-ignore", *ignore_paths], cwd=root, capture_output=True, text=True, check=True).stdout.splitlines()
    assert set(ignored) == set(ignore_paths)
    result = {"status": "PASS", "executed_at_utc": datetime.now(timezone.utc).isoformat(), "python": sys.version,
              "table_counts": {k: len(v) for k, v in tables.items()}, "total_records": sum(map(len, tables.values())),
              "independent_kpis": calculated, "source_database_rows_equal": True,
              "byte_identical_outputs": identical, "staged_files": [], "secret_pattern_findings": suspicious,
              "ignored_paths_checked": ignored, "file_inventory": inventory}
    destination = root / "reports/evidence/audit-results.json"
    destination.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k not in ("file_inventory", "python")}, indent=2))


if __name__ == "__main__":
    main()
