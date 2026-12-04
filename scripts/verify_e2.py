"""Exercise real dbt failure cases, restore data, and prove repeated E2 results."""

import hashlib
import json
from pathlib import Path

from enterpriseiq.contracts import Config
from enterpriseiq.e2 import dbt_command, reconcile
from enterpriseiq.postgres import ROOT, connect, ingest_postgres
from enterpriseiq.sources import write_json


def business_snapshot() -> str:
    contents = {}
    with connect() as db:
        tables = db.execute("SELECT tablename FROM pg_tables WHERE schemaname='e2_marts' ORDER BY tablename").fetchall()
        for (table,) in tables:
            columns = [r[0] for r in db.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='e2_marts' AND table_name=%s AND column_name<>'source_load_id' ORDER BY ordinal_position", (table,))]
            rows = db.execute(f"SELECT {','.join(columns)} FROM e2_marts.{table}").fetchall()
            contents[table] = sorted(json.dumps(row, default=str) for row in rows)
    return hashlib.sha256(json.dumps(contents, sort_keys=True).encode()).hexdigest()


def expected_dbt_failure(name: str, selection: str, evidence: Path) -> dict:
    failed = False
    try:
        dbt_command(["test", "--select", selection], evidence / name)
    except RuntimeError:
        failed = True
    payload = json.loads((ROOT / "dbt/target/run_results.json").read_text())
    results = payload["results"]
    assert failed and results and all(r["status"] == "fail" and r["failures"] > 0 for r in results), (name, results)
    return {"scenario": name, "status": "PASS", "expected_test_failure": True,
            "observed": [{"test": r["unique_id"], "status": r["status"], "violations": r["failures"]} for r in results]}


def main() -> None:
    output = ROOT / "artifacts/e2"
    evidence = output / "faults"
    faults = []
    with connect() as db:
        payment = db.execute("SELECT payment_id, amount_cents FROM e2_raw.payments ORDER BY payment_id LIMIT 1").fetchone()
        db.execute("UPDATE e2_raw.payments SET amount_cents=amount_cents+1 WHERE payment_id=%s", (payment[0],))
    try:
        faults.append(expected_dbt_failure("payment_mismatch", "payment_reconciliation", evidence))
    finally:
        with connect() as db:
            db.execute("UPDATE e2_raw.payments SET amount_cents=%s WHERE payment_id=%s", (payment[1], payment[0]))
    with connect() as db:
        period = db.execute("SELECT min(period) FROM e2_marts.monthly_commercial_performance").fetchone()[0]
        db.execute("UPDATE e2_marts.monthly_commercial_performance SET net_revenue_cents=net_revenue_cents+1 WHERE period=%s", (period,))
    try:
        faults.append(expected_dbt_failure("one_cent_kpi_drift", "kpi_drift", evidence))
        try:
            reconcile(output / "baseline/enterpriseiq.sqlite", output / "baseline/source", evidence / "drift_reconcile", Config())
        except RuntimeError:
            faults[-1]["reconciliation_rejected"] = True
        else:
            raise AssertionError("Reconciliation accepted a one-cent mart discrepancy")
    finally:
        with connect() as db:
            db.execute("UPDATE e2_marts.monthly_commercial_performance SET net_revenue_cents=net_revenue_cents-1 WHERE period=%s", (period,))
    with connect() as db:
        inserted = db.execute("INSERT INTO e2_marts.fct_sales SELECT * FROM e2_marts.fct_sales LIMIT 1 RETURNING ctid::text").fetchone()[0]
    try:
        faults.append(expected_dbt_failure("duplicate_fact", "unique_fct_sales_order_item_id", evidence))
    finally:
        with connect() as db:
            db.execute("DELETE FROM e2_marts.fct_sales WHERE ctid=%s::tid", (inserted,))
    first = business_snapshot()
    loaded = ingest_postgres(output / "baseline/source", output / "repeat_load", Config())
    try:
        reconcile(output / "baseline/enterpriseiq.sqlite", output / "baseline/source", evidence / "stale_mart", Config())
    except ValueError as exc:
        assert "lineage mismatch" in str(exc)
        faults.append({"scenario": "stale_mart_after_raw_refresh", "status": "PASS", "reconciliation_rejected": True})
    else:
        raise AssertionError("Old marts accepted after raw refresh")
    dbt_command(["build"], output / "repeat")
    second = business_snapshot()
    assert first == second, "Business mart contents changed after identical reload/build"
    report = reconcile(output / "baseline/enterpriseiq.sqlite", output / "baseline/source", output, Config())
    dbt_command(["docs", "generate"], output)
    write_json(output / "failure_and_repeatability.json", {"status": "PASS", "synthetic": True,
        "faults": faults, "first_business_sha256": first, "second_business_sha256": second,
        "postgres_row_counts": loaded["row_counts"], "reconciliation": report["status"]})
    print(json.dumps({"status": "PASS", "faults_detected": len(faults), "repeat_business_hash": second}))


if __name__ == "__main__":
    main()
