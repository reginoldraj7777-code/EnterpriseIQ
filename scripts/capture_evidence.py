"""Capture actual local artifacts and environment; never invent execution results."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import shutil
import sqlite3
import subprocess
import sys
import xml.etree.ElementTree as ET

from enterpriseiq.sources import write_json


def main() -> None:
    project = Path(__file__).resolve().parents[1]
    evidence = project / "reports/evidence"
    junit = ET.parse(evidence / "pytest.xml").getroot()
    suites = list(junit.iter("testsuite"))
    totals = {name: sum(int(suite.attrib.get(name, 0)) for suite in suites)
              for name in ("tests", "failures", "errors", "skipped")}
    if totals["tests"] == 0 or totals["failures"] or totals["errors"] or totals["skipped"]:
        raise RuntimeError("Cannot capture PASS evidence: test suite did not fully pass")
    quality = json.loads((project / "artifacts/e1/data_quality.json").read_text())
    verification = json.loads((project / "artifacts/verification/verification.json").read_text())
    if quality["status"] != "PASS" or verification["status"] != "PASS":
        raise RuntimeError("Cannot capture PASS evidence: quality or verification failed")
    for name in ("data_quality.json", "data_quality.md", "kpis.json", "kpis.md", "run_manifest.json"):
        shutil.copyfile(project / "artifacts/e1" / name, evidence / name)
    shutil.copyfile(project / "artifacts/verification/verification.json", evidence / "verification.json")
    implementation = [*sorted((project / "src").rglob("*.py")), *sorted((project / "src").rglob("*.sql")),
                      *sorted((project / "tests").rglob("*.py")), *sorted((project / "tests/fixtures").glob("*.json")),
                      *sorted((project / "scripts").glob("*.py")), project / "config/e1.toml",
                      project / "pyproject.toml", project / "requirements-dev.txt"]
    preserved = [project / "docs/00_MASTER_CONTINUITY.md", project / "docs/01_ENTERPRISEIQ_BUILD_BRIEF.md"]
    hashes = lambda paths: {path.relative_to(project).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
    pip_check = subprocess.run([sys.executable, "-m", "pip", "check"], check=True, capture_output=True, text=True).stdout.strip()
    git_version = subprocess.run(["git", "--version"], check=True, capture_output=True, text=True).stdout.strip()
    summary = {"status": "PASS", "synthetic": True, "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(), "os": platform.system(), "sqlite": sqlite3.sqlite_version,
        "git": git_version, "pip_check": pip_check, "pytest": totals,
        "dirty_scenarios_passed": verification["dirty_scenarios_passed"],
        "input_records": sum(quality["input_counts"].values()), "source_tables": len(quality["input_counts"]),
        "implementation_sha256": hashes(implementation), "preserved_document_sha256": hashes(preserved)}
    write_json(evidence / "execution_summary.json", summary)
    print(json.dumps({key: summary[key] for key in ("status", "pytest", "dirty_scenarios_passed", "input_records", "source_tables")}, indent=2))


if __name__ == "__main__":
    main()
