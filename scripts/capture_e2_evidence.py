"""Capture actual E2 results, export datasets and keep secrets out of evidence."""

from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

from enterpriseiq.postgres import ROOT, connect, load_environment
from enterpriseiq.sources import write_json


def main() -> None:
    load_environment()
    destination = ROOT / "reports/e2"
    destination.mkdir(parents=True, exist_ok=True)
    output = ROOT / "artifacts/e2"
    for name in ("reconciliation.json", "reconciliation.md", "failure_and_repeatability.json"):
        shutil.copyfile(output / name, destination / name)
    load_reports = [p for p in (output / "load/postgres_load.json", output / "repeat_load/postgres_load.json") if p.is_file()]
    current_load = max(load_reports, key=lambda p: p.stat().st_mtime)
    assert json.loads(current_load.read_text())["load_id"] == json.loads((output / "reconciliation.json").read_text())["load_id"]
    shutil.copyfile(current_load, destination / "postgres_load.json")
    manifest = json.loads((ROOT / "dbt/target/manifest.json").read_text())
    builds = [p for p in (output / "dbt_build_results.json", output / "repeat/dbt_build_results.json") if p.is_file()]
    if not builds:
        raise RuntimeError("No preserved actual dbt build results; execute the E2 run/verification command first")
    results = json.loads(max(builds, key=lambda p: p.stat().st_mtime).read_text())
    statuses = Counter(r["status"] for r in results["results"])
    assert all(status in ("pass", "success") for status in statuses)
    write_json(destination / "dbt_results.json", {
        "generated_at": results["metadata"]["generated_at"], "dbt_version": results["metadata"]["dbt_version"],
        "status_counts": dict(statuses), "results": [{"id": r["unique_id"], "status": r["status"], "failures": r.get("failures")} for r in results["results"]]})
    lineage = {key: {"relation": node.get("relation_name"), "description": node.get("description"), "depends_on": node["depends_on"]["nodes"]}
               for key, node in manifest["nodes"].items() if node["resource_type"] == "model"}
    write_json(destination / "model_lineage.json", lineage)
    exports = output / "exports"
    exports.mkdir(exist_ok=True)
    with connect() as db:
        version = db.execute("SELECT version()").fetchone()[0]
        marts = db.execute("SELECT tablename FROM pg_tables WHERE schemaname='e2_marts' ORDER BY tablename").fetchall()
        counts = {}
        for (table,) in marts:
            cursor = db.execute(f"SELECT * FROM e2_marts.{table}")
            rows = cursor.fetchall()
            counts[table] = len(rows)
            with (exports / f"SYNTHETIC_{table}.csv").open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle, lineterminator="\n")
                writer.writerow([column.name for column in cursor.description])
                writer.writerows(rows)
    junit = ET.parse(destination / "pytest.xml").getroot()
    suites = list(junit.iter("testsuite"))
    tests = {k: sum(int(s.attrib.get(k, 0)) for s in suites) for k in ("tests", "failures", "errors", "skipped")}
    assert tests["tests"] and tests["failures"] == tests["errors"] == tests["skipped"] == 0
    precision_cases = [case for case in junit.iter("testcase") if case.attrib.get("name", "").startswith("test_reconciliation_never_truncates")]
    if len(precision_cases) == 2:
        precision_tests = {"tests": 2, "failures": 0, "errors": 0, "skipped": 0, "included_in_full_suite": True}
    else:
        precision_suites = list(ET.parse(destination / "precision-tests.xml").getroot().iter("testsuite"))
        precision_tests = {k: sum(int(s.attrib.get(k, 0)) for s in precision_suites) for k in ("tests", "failures", "errors", "skipped")}
    assert precision_tests["tests"] == 2 and precision_tests["failures"] == precision_tests["errors"] == precision_tests["skipped"] == 0
    code_paths = [*sorted((ROOT / "src").rglob("*.py")), *sorted((ROOT / "src").rglob("*.sql")),
                  *sorted((ROOT / "dbt/models").rglob("*.sql")), *sorted((ROOT / "dbt/models").rglob("*.yml")),
                  *sorted((ROOT / "dbt/tests").glob("*.sql")), *sorted((ROOT / "dbt/macros").glob("*.sql")),
                  ROOT / "compose.yaml", ROOT / "config/e1.toml", ROOT / "requirements-e2-lock.txt", ROOT / "dbt/dbt_project.yml", ROOT / "dbt/profiles.yml",
                  ROOT / "tests/test_e2.py", ROOT / "scripts/verify_e2.py", Path(__file__).resolve()]
    check = subprocess.run([sys.executable, "-m", "pip", "check"], capture_output=True, text=True, check=True).stdout.strip()
    report = {"status": "PASS", "synthetic": True, "executed_at_utc": datetime.now(timezone.utc).isoformat(),
              "python": platform.python_version(), "platform": platform.platform(), "postgres": version,
              "pip_check": check, "pytest": tests, "precision_tests": precision_tests, "dbt_status_counts": dict(statuses), "mart_rows": counts,
              "dbt_docs_generated": (ROOT / "dbt/target/catalog.json").is_file(),
              "code_sha256": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in code_paths}}
    write_json(destination / "execution_summary.json", report)
    # Never print secret values. Scan candidate evidence, including failure traces.
    secret = os.environ["DBT_ENV_SECRET_PG_PASSWORD"]
    for path in destination.rglob("*"):
        if path.is_file():
            assert secret.encode() not in path.read_bytes(), f"Credential found in {path.name}"
    print(json.dumps({k: report[k] for k in ("status", "pytest", "dbt_status_counts", "mart_rows")}, indent=2))


if __name__ == "__main__":
    main()
