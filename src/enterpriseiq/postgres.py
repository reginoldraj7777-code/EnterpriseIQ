"""Optional E2 adapter: validate first, replace ten raw tables in one transaction."""

from dataclasses import asdict
from datetime import date
import json
import os
from pathlib import Path
from uuid import uuid4

from enterpriseiq.contracts import Config, SCHEMA
from enterpriseiq.pipeline import DataRejected
from enterpriseiq.sources import source_hashes, write_json
from enterpriseiq.validation import validate, write_quality_report

ROOT = Path(__file__).resolve().parents[2]


def load_environment() -> None:
    """Load ignored local config without overriding explicitly supplied environment."""
    path = ROOT / ".env.e2"
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if line and not line.startswith("#") and "=" in line:
                name, value = line.split("=", 1)
                os.environ.setdefault(name, value)
    os.environ.setdefault("DBT_SEND_ANONYMOUS_USAGE_STATS", "false")


def connect():
    """Import optional driver lazily so E1 remains dependency-free."""
    __tracebackhide__ = True
    import psycopg

    load_environment()
    password = os.environ.get("DBT_ENV_SECRET_PG_PASSWORD")
    if not password:
        raise ValueError("Missing DBT_ENV_SECRET_PG_PASSWORD; dot-source scripts/e2-env.ps1")
    try:
        return psycopg.connect(host=os.environ.get("PGHOST", "127.0.0.1"),
            port=int(os.environ.get("PGPORT", "55432")), user=os.environ.get("PGUSER", "enterpriseiq"),
            dbname=os.environ.get("PGDATABASE", "enterpriseiq"), password=password, connect_timeout=10)
    except psycopg.Error:
        # Suppress driver frames/locals that can expose passwords in pytest failures.
        raise RuntimeError("PostgreSQL connection failed; check service, host/port, credentials and sandbox TCP permissions") from None


def ingest_postgres(source: Path, output: Path, config: Config) -> dict:
    result = validate(source, config)
    output.mkdir(parents=True, exist_ok=True)
    write_quality_report(result, source, output, config)
    if not result.valid:
        raise DataRejected(f"Rejected batch: {len(result.issues)} issues; see {output / 'data_quality.md'}")
    hashes = source_hashes(source)
    load_id = str(uuid4())
    # DDL, truncate, inserts, metadata and count checks commit or roll back together.
    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(17012026)")
            cursor.execute("CREATE SCHEMA IF NOT EXISTS e2_raw")
            cursor.execute("SET LOCAL search_path TO e2_raw, public")
            cursor.execute((ROOT / "src/enterpriseiq/sql/postgres_schema.sql").read_text())
            cursor.execute("TRUNCATE " + ", ".join(SCHEMA))
            cursor.execute("""INSERT INTO ingestion_runs
                (load_id, source_hashes, config, row_counts, synthetic)
                VALUES (%s, %s::jsonb, %s::jsonb, %s::jsonb, true)""",
                (load_id, json.dumps(hashes), json.dumps(asdict(config)), json.dumps(result.input_counts)))
            for table, fields in SCHEMA.items():
                values = []
                for number, row in enumerate(result.tables[table], 2):
                    values.append(tuple(date.fromisoformat(row[name]) if spec.kind == "date" else row[name]
                                        for name, spec in fields.items()) + (load_id, number))
                cursor.executemany(f"INSERT INTO {table} ({','.join(fields)}, _load_id, _source_row) "
                                   f"VALUES ({','.join(['%s'] * (len(fields) + 2))})", values)
            actual = {}
            for table in SCHEMA:
                cursor.execute(f"SELECT count(*) FROM {table}")
                actual[table] = cursor.fetchone()[0]
            if actual != result.input_counts:
                raise RuntimeError("PostgreSQL source/target count mismatch; transaction rolled back")
            cursor.execute("SELECT version()")
            version = cursor.fetchone()[0]
    report = {"status": "PASS", "synthetic": True, "load_id": load_id,
              "row_counts": actual, "source_sha256": hashes, "config": asdict(config), "postgres_version": version}
    write_json(output / "postgres_load.json", report)
    return report
