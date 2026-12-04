"""E2 adapter failure paths and opt-in real PostgreSQL integration checks."""

from copy import deepcopy
import json
import os
import sqlite3

import pytest

from enterpriseiq.contracts import Config
from enterpriseiq.e2 import CORE, normalize_kpis, reconcile
from enterpriseiq.pipeline import DataRejected, run
from enterpriseiq.postgres import connect, ingest_postgres
from enterpriseiq.sources import write_sources


@pytest.mark.parametrize("amount", ["100.5", "NaN"])
def test_reconciliation_never_truncates_fractional_or_nonfinite_cents(amount):
    row = {"period": "2026-01", **dict.fromkeys(CORE, 0)}
    row["net_revenue_cents"] = amount
    with pytest.raises(ValueError):
        normalize_kpis([row])


def test_connection_failure_hides_driver_credentials(monkeypatch):
    psycopg = pytest.importorskip("psycopg", reason="Optional E2 PostgreSQL driver is not installed")
    import traceback
    monkeypatch.setenv("DBT_ENV_SECRET_PG_PASSWORD", "audit-sentinel-secret")
    def fail(**kwargs):
        raise psycopg.OperationalError("driver password=" + kwargs["password"])
    monkeypatch.setattr(psycopg, "connect", fail)
    try:
        connect()
    except RuntimeError as exc:
        assert "audit-sentinel-secret" not in "".join(traceback.format_exception(exc))
    else:
        pytest.fail("A connection error must propagate as a sanitized failure")


@pytest.mark.parametrize("damage,code", [("duplicate", "duplicate"), ("missing", "missing"), ("foreign_key", "foreign_key")])
def test_e2_rejects_before_database_connection(source, tmp_path, monkeypatch, damage, code):
    folder, tables = source
    if damage == "duplicate":
        tables["orders"].append(deepcopy(tables["orders"][0]))
    elif damage == "missing":
        tables["customers"][0]["customer_id"] = ""
    else:
        tables["order_items"][0]["product_id"] = "NOT_A_PRODUCT"
    write_sources(folder, tables)
    def forbidden():
        pytest.fail("Rejected data must never open a PostgreSQL connection")
    monkeypatch.setattr("enterpriseiq.postgres.connect", forbidden)
    with pytest.raises(DataRejected):
        ingest_postgres(folder, tmp_path / "report", Config())
    report = json.loads((tmp_path / "report/data_quality.json").read_text())
    assert code in {issue["code"] for issue in report["issues"]}
    assert sum(report["accepted_counts"].values()) == 0


def test_reconciliation_rejects_different_sqlite_source_snapshot(tmp_path):
    baseline = tmp_path / "baseline"
    run(baseline, Config())
    with sqlite3.connect(baseline / "enterpriseiq.sqlite") as db:
        db.execute("UPDATE channels SET channel_name = 'Different snapshot'")
    with pytest.raises(ValueError, match="SQLite/source content mismatch"):
        reconcile(baseline / "enterpriseiq.sqlite", baseline / "source", tmp_path / "report", Config())


requires_postgres = pytest.mark.skipif(os.environ.get("E2_POSTGRES_TESTS") != "1",
                                      reason="Set E2_POSTGRES_TESTS=1 to test the actual E2 PostgreSQL instance")


@requires_postgres
def test_postgres_reload_is_repeatable_and_preserves_types(source, tmp_path):
    folder, _ = source
    one = ingest_postgres(folder, tmp_path / "one", Config())
    two = ingest_postgres(folder, tmp_path / "two", Config())
    assert one["row_counts"] == two["row_counts"]
    assert one["source_sha256"] == two["source_sha256"]
    assert one["load_id"] != two["load_id"]
    with connect() as db:
        assert db.execute("SELECT count(*) FROM e2_raw.orders").fetchone()[0] == 300
        assert db.execute("SELECT pg_typeof(ordered_on)::text FROM e2_raw.orders LIMIT 1").fetchone()[0] == "date"
        assert db.execute("SELECT pg_typeof(unit_price_cents)::text FROM e2_raw.order_items LIMIT 1").fetchone()[0] == "bigint"


@requires_postgres
def test_postgres_failed_load_rolls_back_truncation_and_metadata(source, tmp_path):
    import psycopg
    folder, _ = source
    ingest_postgres(folder, tmp_path / "valid", Config())
    with connect() as db:
        before = db.execute("SELECT count(*), min(_load_id::text) FROM e2_raw.order_items").fetchone()
        metadata_before = db.execute("SELECT count(*) FROM e2_raw.ingestion_runs").fetchone()[0]
        # Existing records survive NOT VALID; a subsequent valid-source INSERT must fail.
        db.execute("ALTER TABLE e2_raw.order_items ADD CONSTRAINT audit_force_failure CHECK(quantity < 0) NOT VALID")
    try:
        with pytest.raises(psycopg.errors.CheckViolation):
            ingest_postgres(folder, tmp_path / "failed", Config())
        with connect() as db:
            assert db.execute("SELECT count(*), min(_load_id::text) FROM e2_raw.order_items").fetchone() == before
            assert db.execute("SELECT count(*) FROM e2_raw.ingestion_runs").fetchone()[0] == metadata_before
    finally:
        with connect() as db:
            db.execute("ALTER TABLE e2_raw.order_items DROP CONSTRAINT audit_force_failure")


@requires_postgres
def test_postgres_dirty_batch_preserves_current_snapshot(source, tmp_path):
    folder, tables = source
    loaded = ingest_postgres(folder, tmp_path / "valid", Config())
    tables["orders"].append(deepcopy(tables["orders"][0]))
    write_sources(folder, tables)
    with pytest.raises(DataRejected):
        ingest_postgres(folder, tmp_path / "dirty", Config())
    with connect() as db:
        assert db.execute("SELECT DISTINCT _load_id::text FROM e2_raw.orders").fetchall() == [(loaded["load_id"],)]
