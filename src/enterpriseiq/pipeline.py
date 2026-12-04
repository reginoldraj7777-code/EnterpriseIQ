"""Validate before loading; atomically publish a complete, reconciled SQLite database."""

from dataclasses import asdict
import hashlib
from importlib.resources import files
import json
import logging
from pathlib import Path
import sqlite3
import tempfile

from enterpriseiq.contracts import Config, SCHEMA
from enterpriseiq.metrics import sql_metrics, source_metrics
from enterpriseiq.sources import generate, source_hashes, write_json
from enterpriseiq.validation import validate, write_quality_report

LOGGER = logging.getLogger(__name__)


class DataRejected(ValueError):
    """The entire source batch failed validation; previous database is untouched."""


def logical_database_hash(connection: sqlite3.Connection) -> str:
    contents = {table: [tuple(row) for row in connection.execute(f'SELECT * FROM "{table}" ORDER BY "{next(iter(fields))}"')]
                for table, fields in SCHEMA.items()}
    return hashlib.sha256(json.dumps(contents, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def ingest(source: Path, output: Path, config: Config) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    result = validate(source, config)
    write_quality_report(result, source, output, config)
    if not result.valid:
        LOGGER.error("Rejected source batch: %d issues. See %s", len(result.issues), output / "data_quality.md")
        raise DataRejected(f"{len(result.issues)} validation issues; database not modified. See {output / 'data_quality.md'}")
    LOGGER.info("Validated %d synthetic records across %d tables", sum(result.input_counts.values()), len(SCHEMA))
    with tempfile.NamedTemporaryFile(prefix="enterpriseiq-", suffix=".sqlite", dir=output, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        connection = sqlite3.connect(temporary)
        try:
            connection.executescript(files("enterpriseiq").joinpath("sql/schema.sql").read_text(encoding="utf-8"))
            with connection:
                for table, fields in SCHEMA.items():
                    placeholders = ",".join("?" for _ in fields)
                    connection.executemany(f'INSERT INTO "{table}" ({",".join(fields)}) VALUES ({placeholders})',
                                           [tuple(row[field] for field in fields) for row in result.tables[table]])
            if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or connection.execute("PRAGMA foreign_key_check").fetchall():
                raise RuntimeError("SQLite integrity checks failed")
            kpis = sql_metrics(connection)
            source_kpis = source_metrics(result.tables)
            if kpis != source_kpis:
                raise RuntimeError("SQL/source KPI reconciliation failed; database not published")
            database_hash = logical_database_hash(connection)
        finally:
            connection.close()
        temporary.replace(output / "enterpriseiq.sqlite")
    finally:
        temporary.unlink(missing_ok=True)
    payload = {"synthetic": True, "currency": config.currency, "as_of_date": config.as_of_date,
               "period_basis": "order month, adjusted for all observed returns through as_of_date",
               "source_sql_reconciliation": "PASS", "periods": kpis}
    write_json(output / "kpis.json", payload)
    lines = ["# EnterpriseIQ E1 KPIs — SYNTHETIC", "", f"EUR; order cohorts, as of {config.as_of_date}. Tax and shipping excluded.", "",
             "| Order month | Gross sales EUR | Discounts EUR | Refunds EUR | Net revenue EUR | COGS EUR | Gross profit EUR | Gross margin % |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    from decimal import Decimal
    for row in kpis:
        amounts = [f"{Decimal(row[name]) / 100:,.2f}" for name in ("gross_sales_cents", "discounts_cents", "refunds_cents", "net_revenue_cents", "cogs_cents", "gross_profit_cents")]
        lines.append(f"| {row['period']} | " + " | ".join(amounts) + f" | {row['gross_margin_pct'] if row['gross_margin_pct'] is not None else 'N/A'} |")
    lines.extend(["", "Source Python versus SQLite reconciliation: **PASS**, exact cents and quantities for every period.",
                  "", "These are generated scenario values, not real company results or causal estimates."])
    (output / "kpis.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    manifest = {"synthetic": True, "version": "0.1.0", "config": asdict(config),
                "source_sha256": source_hashes(source), "row_counts": result.input_counts,
                "logical_database_sha256": database_hash, "source_sql_reconciliation": "PASS"}
    write_json(output / "run_manifest.json", manifest)
    LOGGER.info("Published %s; all source/SQL KPIs reconcile", output / "enterpriseiq.sqlite")
    return payload


def run(output: Path, config: Config) -> dict:
    generate(output / "source", config)
    return ingest(output / "source", output, config)
