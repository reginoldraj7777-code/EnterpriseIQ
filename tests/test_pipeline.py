from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest

from conftest import CORRUPTIONS
from enterpriseiq.contracts import Config, SCHEMA, rate_amount
from enterpriseiq.metrics import percentage
from enterpriseiq.pipeline import DataRejected, ingest, run
from enterpriseiq.sources import generate, source_hashes, write_sources
from enterpriseiq.validation import validate


def test_valid_ingestion_and_scenario(tmp_path):
    payload = run(tmp_path, Config())
    assert payload["source_sql_reconciliation"] == "PASS"
    jan, feb = payload["periods"]
    assert feb["net_revenue_cents"] > jan["net_revenue_cents"]
    assert float(feb["gross_margin_pct"]) < float(jan["gross_margin_pct"])
    assert feb["gross_profit_cents"] < jan["gross_profit_cents"]
    with sqlite3.connect(tmp_path / "enterpriseiq.sqlite") as connection:
        for table in SCHEMA:
            assert connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0] > 0
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    report = json.loads((tmp_path / "data_quality.json").read_text())
    assert report["issue_count"] == 0
    assert report["accepted_counts"] == report["input_counts"]


@pytest.mark.parametrize("case", CORRUPTIONS, ids=lambda c: c["name"])
def test_corrupted_fixtures_reject_entire_batch(source, tmp_path, case):
    folder, tables = source
    if case.get("action") == "duplicate":
        tables[case["table"]].append(deepcopy(tables[case["table"]][0]))
    else:
        tables[case["table"]][case.get("index", 0)][case["field"]] = case["value"]
    write_sources(folder, tables)
    output = tmp_path / "rejected"
    with pytest.raises(DataRejected):
        ingest(folder, output, Config())
    report = json.loads((output / "data_quality.json").read_text())
    assert case["expected"] in {issue["code"] for issue in report["issues"]}
    assert sum(report["accepted_counts"].values()) == 0
    assert not (output / "enterpriseiq.sqlite").exists()


def test_rejected_batch_preserves_last_good_database(source, tmp_path):
    folder, tables = source
    output = tmp_path / "loaded"
    ingest(folder, output, Config())
    before = (output / "enterpriseiq.sqlite").read_bytes()
    tables["orders"].append(tables["orders"][0])
    write_sources(folder, tables)
    with pytest.raises(DataRejected):
        ingest(folder, output, Config())
    assert (output / "enterpriseiq.sqlite").read_bytes() == before


@pytest.mark.parametrize("damage", ["missing_column", "extra_column", "duplicate_header", "short_row", "extra_value", "missing_file", "empty_table", "bad_encoding"])
def test_source_contract_damage(source, damage):
    folder, _ = source
    target = folder / "regions.csv"
    text = target.read_text()
    if damage == "missing_column":
        target.write_text("region_id\nR1\n")
    elif damage == "extra_column":
        target.write_text("region_id,region_name,extra\nR1,North,x\n")
    elif damage == "duplicate_header":
        target.write_text("region_id,region_id\nR1,R1\n")
    elif damage == "short_row":
        target.write_text(text + "R5\n")
    elif damage == "extra_value":
        target.write_text(text + "R5,Name,Extra\n")
    elif damage == "missing_file":
        target.unlink()
    elif damage == "empty_table":
        target.write_text("region_id,region_name\n")
    else:
        target.write_bytes(b"\xff\xfeinvalid")
    assert not validate(folder, Config()).valid


def test_reproducibility_from_fresh_run(tmp_path):
    first, second = tmp_path / "one", tmp_path / "two"
    assert run(first, Config()) == run(second, Config())
    assert source_hashes(first / "source") == source_hashes(second / "source")
    for filename in ("run_manifest.json", "data_quality.json", "kpis.json", "kpis.md"):
        assert (first / filename).read_bytes() == (second / filename).read_bytes()


def test_seed_changes_data(tmp_path):
    generate(tmp_path / "a", Config(seed=42))
    generate(tmp_path / "b", Config(seed=43))
    assert source_hashes(tmp_path / "a") != source_hashes(tmp_path / "b")


def test_financial_formula_and_no_payment_fanout(tmp_path, financial_tables):
    write_sources(tmp_path / "source", financial_tables)
    result = ingest(tmp_path / "source", tmp_path / "output", Config())["periods"]
    assert result == [{"period": "2026-01", "sold_quantity": 2, "returned_quantity": 1,
        "gross_sales_cents": 20000, "discounts_cents": 1000, "refunds_cents": 9500,
        "net_revenue_cents": 9500, "cogs_cents": 6000, "gross_profit_cents": 3500,
        "gross_margin_pct": "36.842105"}]


def test_nonrestocked_return_keeps_cost(tmp_path, financial_tables):
    financial_tables["returns"][0]["restocked"] = 0
    write_sources(tmp_path / "source", financial_tables)
    row = ingest(tmp_path / "source", tmp_path / "output", Config())["periods"][0]
    assert row["cogs_cents"] == 12000
    assert row["gross_profit_cents"] == -2500


def test_multiple_partial_returns_and_zero_revenue(tmp_path, financial_tables):
    refund = deepcopy(financial_tables["returns"][0])
    refund["return_id"] = "RT2"
    financial_tables["returns"].append(refund)
    write_sources(tmp_path / "source", financial_tables)
    row = ingest(tmp_path / "source", tmp_path / "output", Config())["periods"][0]
    assert row["gross_sales_cents"] == 20000
    assert row["net_revenue_cents"] == 0
    assert row["cogs_cents"] == 0
    assert row["gross_margin_pct"] is None
    refund = deepcopy(refund)
    refund["return_id"] = "RT3"
    financial_tables["returns"].append(refund)
    write_sources(tmp_path / "source", financial_tables)
    assert "return_quantity" in {issue.code for issue in validate(tmp_path / "source", Config()).issues}


def test_cancelled_order_activity_rejected(tmp_path, financial_tables):
    financial_tables["orders"][0]["status"] = "cancelled"
    write_sources(tmp_path / "source", financial_tables)
    assert "cancelled_activity" in {issue.code for issue in validate(tmp_path / "source", Config()).issues}


def test_no_returns_is_valid(tmp_path, financial_tables):
    financial_tables["returns"] = []
    write_sources(tmp_path / "source", financial_tables)
    row = ingest(tmp_path / "source", tmp_path / "output", Config())["periods"][0]
    assert row["net_revenue_cents"] == 19000
    assert row["cogs_cents"] == 12000


@pytest.mark.parametrize("cents,bps,expected", [(1, 5000, 1), (99, 1900, 19), (101, 500, 5)])
def test_half_up_rounding(cents, bps, expected):
    assert rate_amount(cents, bps) == expected


def test_undefined_margin():
    assert percentage(0, 0) is None


@pytest.mark.parametrize("kwargs", [{"baseline_orders": 0}, {"seed": True}, {"tax_bps": 10001}, {"currency": "USD"}, {"as_of_date": "2026-01-01"}])
def test_invalid_config(kwargs):
    with pytest.raises(ValueError):
        Config(**kwargs)


def test_cli_run_and_rejection_exit_codes(tmp_path):
    project = Path(__file__).resolve().parents[1]
    command = [sys.executable, "-m", "enterpriseiq"]
    result = subprocess.run(command + ["run", "--output", str(tmp_path / "cli")], cwd=project, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    (tmp_path / "cli/source/orders.csv").write_text("bad\nvalue\n")
    result = subprocess.run(command + ["ingest", "--source", str(tmp_path / "cli/source"), "--output", str(tmp_path / "rejected")], cwd=project, capture_output=True, text=True)
    assert result.returncode == 2
    assert "validation issues" in result.stderr
