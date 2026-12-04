"""E2 orchestration and three-layer reconciliation, separate from the E1 CLI."""

import argparse
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

from enterpriseiq.contracts import Config, SCHEMA, read_config
from enterpriseiq.metrics import sql_metrics, source_metrics
from enterpriseiq.pipeline import DataRejected, run
from enterpriseiq.postgres import ROOT, connect, ingest_postgres, load_environment
from enterpriseiq.sources import source_hashes, write_json
from enterpriseiq.validation import validate

CORE = ("gross_sales_cents", "net_revenue_cents", "cogs_cents", "gross_profit_cents", "gross_margin_pct")


def normalize_kpis(rows: list[dict]) -> list[dict]:
    """Preserve exact-cent reconciliation; never truncate a fractional-cent defect."""
    output = []
    for row in rows:
        normalized = {"period": row["period"]}
        for name in CORE:
            value = row[name]
            if value is None:
                normalized[name] = None
                continue
            number = Decimal(str(value))
            if not number.is_finite():
                raise ValueError(f"Non-finite KPI: {name}")
            if name == "gross_margin_pct":
                normalized[name] = str(number.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP))
            else:
                if number != number.to_integral_value():
                    raise ValueError(f"Fractional-cent KPI: {name}; exact cents required")
                normalized[name] = int(number)
        output.append(normalized)
    return output


def dbt_command(arguments: list[str], evidence: Path) -> None:
    load_environment()
    executable = Path(sys.executable).parent / ("dbt.exe" if os.name == "nt" else "dbt")
    command = [str(executable), *arguments, "--project-dir", str(ROOT / "dbt"), "--profiles-dir", str(ROOT / "dbt")]
    process = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                             env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    output = process.stdout + process.stderr
    secret = os.environ.get("DBT_ENV_SECRET_PG_PASSWORD", "")
    if secret:
        output = output.replace(secret, "[REDACTED]")
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / ("dbt_" + arguments[0] + ".log")).write_text(output, encoding="utf-8")
    print(output.encode(sys.stdout.encoding or "utf-8", errors="backslashreplace").decode(sys.stdout.encoding or "utf-8"))
    if process.returncode:
        raise RuntimeError(f"dbt {' '.join(arguments)} failed (exit {process.returncode}); see {evidence}")
    if arguments[0] == "build":
        # docs generate can replace run_results.json; preserve actual build outcomes now.
        write_json(evidence / "dbt_build_results.json",
                   json.loads((ROOT / "dbt/target/run_results.json").read_text()))


def reconcile(sqlite_path: Path, source: Path, output: Path, config: Config) -> dict:
    """Compare source Python, E1 SQLite, PG raw SQL and dbt marts; never use expected constants."""
    output.mkdir(parents=True, exist_ok=True)
    result = validate(source, config)
    if not result.valid:
        raise DataRejected("Cannot reconcile invalid source records")
    if not sqlite_path.is_file():
        raise ValueError("SQLite baseline does not exist; run the E1 pipeline first")
    with sqlite3.connect(sqlite_path) as sqlite:
        sqlite_rows = sql_metrics(sqlite)
        # Guard against a different source snapshot with coincidentally equal monthly totals.
        for table, fields in SCHEMA.items():
            stored = [dict(row) for row in sqlite.execute(f"SELECT {','.join(fields)} FROM {table} ORDER BY {next(iter(fields))}")]
            expected = sorted(result.tables[table], key=lambda row: row[next(iter(fields))])
            if stored != expected:
                raise ValueError(f"SQLite/source content mismatch: {table}")
    from psycopg.rows import dict_row
    with connect() as pg:
        with pg.cursor(row_factory=dict_row) as cursor:
            cursor.execute("SET LOCAL search_path TO e2_raw, public")
            cursor.execute((ROOT / "src/enterpriseiq/sql/postgres_kpis.sql").read_text())
            pg_rows = cursor.fetchall()
            from enterpriseiq.metrics import percentage
            for row in pg_rows:
                row["gross_margin_pct"] = percentage(row["gross_profit_cents"], row["net_revenue_cents"])
            cursor.execute("SELECT * FROM e2_marts.monthly_commercial_performance ORDER BY period")
            mart_rows = cursor.fetchall()
            cursor.execute("SELECT DISTINCT _load_id::text AS load_id FROM e2_raw.orders")
            ids = [r["load_id"] for r in cursor.fetchall()]
            cursor.execute("SELECT DISTINCT source_load_id::text AS load_id FROM e2_marts.fct_sales")
            mart_ids = [r["load_id"] for r in cursor.fetchall()]
            if len(ids) != 1 or ids != mart_ids:
                raise ValueError("Raw/mart load lineage mismatch; rebuild dbt after each raw load")
            cursor.execute("SELECT source_hashes, config FROM e2_raw.ingestion_runs WHERE load_id=%s", (ids[0],))
            metadata = cursor.fetchone()
            from dataclasses import asdict
            if metadata["source_hashes"] != source_hashes(source) or metadata["config"] != asdict(config):
                raise ValueError("PostgreSQL/source hash or configuration mismatch")
            pg_counts = {}
            for table in SCHEMA:
                cursor.execute(f"SELECT count(*) AS n FROM e2_raw.{table}")
                pg_counts[table] = cursor.fetchone()["n"]
    layers = {"source_python": source_metrics(result.tables), "e1_sqlite": sqlite_rows,
              "postgresql_raw": pg_rows, "dbt_mart": mart_rows}
    normalized = {}
    for name, rows in layers.items():
        normalized[name] = normalize_kpis(rows)
    checks = {name: values == normalized["source_python"] for name, values in normalized.items()}
    checks["row_counts"] = pg_counts == result.input_counts
    passed = all(checks.values())
    report = {"status": "PASS" if passed else "FAIL", "synthetic": True,
              "executed_at_utc": datetime.now(timezone.utc).isoformat(), "as_of_date": config.as_of_date,
              "period_basis": "original order month, observed returns through cutoff", "load_id": ids[0],
              "precision": "exact cents; gross margin rounded half up to 6 percentage decimals",
              "checks": checks, "row_counts": pg_counts, "layers": normalized}
    write_json(output / "reconciliation.json", report)
    lines = ["# E2 reconciliation — SYNTHETIC", "", f"Result: **{report['status']}**", "",
             "All amounts are EUR cents. Gross margin is percentage, rounded to six decimals.", "",
             "| Layer | Period | Gross sales | Net revenue | COGS | Gross profit | Gross margin % |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for name, rows in normalized.items():
        lines += [f"| {name} | {r['period']} | " + " | ".join(str(r[k]) for k in CORE) + " |" for r in rows]
    (output / "reconciliation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if not passed:
        raise RuntimeError("KPI/count reconciliation failed; see reconciliation.json")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="EnterpriseIQ E2 PostgreSQL/dbt — SYNTHETIC")
    parser.add_argument("command", choices=("run", "load", "reconcile"))
    parser.add_argument("--config", type=Path, default=Path("config/e1.toml"))
    parser.add_argument("--source", type=Path, default=Path("artifacts/e2/baseline/source"))
    parser.add_argument("--sqlite", type=Path, default=Path("artifacts/e2/baseline/enterpriseiq.sqlite"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/e2"))
    args = parser.parse_args()
    config = read_config(args.config)
    try:
        if args.command == "run":
            baseline = args.output / "baseline"
            run(baseline, config)
            ingest_postgres(baseline / "source", args.output / "load", config)
            dbt_command(["debug"], args.output)
            dbt_command(["build"], args.output)
            dbt_command(["docs", "generate"], args.output)
            report = reconcile(baseline / "enterpriseiq.sqlite", baseline / "source", args.output, config)
        elif args.command == "load":
            report = ingest_postgres(args.source, args.output / "load", config)
        else:
            report = reconcile(args.sqlite, args.source, args.output, config)
        print(json.dumps({"status": report["status"], "output": str(args.output)}, indent=2))
        return 0
    except Exception as exc:
        # Drivers can include connection details; never print credential-bearing exception text.
        load_environment()
        message = str(exc)
        secret = os.environ.get("DBT_ENV_SECRET_PG_PASSWORD", "")
        if secret:
            message = message.replace(secret, "[REDACTED]")
        print(f"E2 failed: {type(exc).__name__}: {message}", file=sys.stderr)
        return 2 if isinstance(exc, DataRejected) else 1


if __name__ == "__main__":
    raise SystemExit(main())
