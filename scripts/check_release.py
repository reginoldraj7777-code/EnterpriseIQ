"""Exercise the release in a disposable PostgreSQL container, including the opt-in mutation tests."""
from collections import Counter
import json
import os
from pathlib import Path
import platform
import secrets
import subprocess
import sys
import tempfile
import time
from xml.etree import ElementTree

import psycopg

ROOT = Path(__file__).resolve().parents[1]
IMAGE = "postgres:17@sha256:ff87138949ad9a46f32ff23bd6852b52ce024a13dffe9b4087be98292cdd3b4f"


def main():
    report_dir = ROOT / "artifacts/release"
    report_dir.mkdir(exist_ok=True, parents=True)
    output = Path(tempfile.mkdtemp(prefix="run-", dir=report_dir))
    print(f"Release evidence: {output}", flush=True)
    secret = secrets.token_urlsafe(32)
    env = dict(os.environ, POSTGRES_PASSWORD=secret, DBT_ENV_SECRET_PG_PASSWORD=secret,
               PGHOST="127.0.0.1", PGUSER="postgres", PGDATABASE="postgres", E2_POSTGRES_TESTS="1",
               DBT_SEND_ANONYMOUS_USAGE_STATS="false", PYTHONUTF8="1")
    container = subprocess.check_output(
        ["docker", "run", "--detach", "--rm", "--label", "enterpriseiq.purpose=release-test",
         "--publish", "127.0.0.1::5432", "--env", "POSTGRES_PASSWORD", IMAGE], env=env, text=True).strip()
    times = {}

    def run(name, *arguments):
        start = time.monotonic()
        with (output / (name + ".log")).open("wb") as stream:
            process = subprocess.run([sys.executable, *map(str, arguments)], cwd=ROOT, env=env,
                                     stdout=stream, stderr=subprocess.STDOUT)
        times[name] = round(time.monotonic()-start, 3)
        if process.returncode:
            raise RuntimeError(f"{name} exited {process.returncode}. See {output / (name + '.log')}")
        print(f"{name} passed ({times[name]} s)", flush=True)

    try:
        binding = subprocess.check_output(["docker", "port", container, "5432/tcp"], text=True).strip()
        address, port = binding.split(":")
        if address != "127.0.0.1":
            raise RuntimeError("Expected disposable PostgreSQL on loopback")
        env["PGPORT"] = port
        for attempt in range(60):
            try:
                with psycopg.connect(host=address, port=int(port), user="postgres", dbname="postgres",
                                     password=secret, connect_timeout=2):
                    break
            except psycopg.OperationalError:
                if attempt == 59:
                    raise RuntimeError("Disposable PostgreSQL did not become ready") from None
                time.sleep(1)
        run("pytest", "-m", "pytest", "-q", "--junitxml", output / "regression.xml")
        suite = ElementTree.parse(output / "regression.xml").find(".//testsuite").attrib
        counts = {k:int(suite[k]) for k in ("tests", "skipped", "errors", "failures")}
        if not counts["tests"] or any(counts[k] for k in ("skipped", "errors", "failures")):
            raise RuntimeError(f"Incomplete regression suite: {counts}")
        warehouse = output / "warehouse"
        run("warehouse", "-m", "enterpriseiq.e2", "run", "--output", warehouse)
        reconciliation = json.loads((warehouse / "reconciliation.json").read_bytes())
        expected = json.loads((ROOT / "reports/e2/reconciliation.json").read_bytes())
        if reconciliation["status"] != "PASS" or reconciliation["layers"] != expected["layers"]:
            raise RuntimeError("Rebuilt financials diverged from the accepted four-layer results")
        run("management", "-m", "enterpriseiq.decision_report", "--output-dir", output)
        brief = (output / "decision_report.md").read_text(encoding="utf-8")
        approved = (ROOT / "reports/e4/decision_report.md").read_text(encoding="utf-8")
        if brief != approved.replace(expected["load_id"], reconciliation["load_id"]):
            raise RuntimeError("Rebuilt decision report differs beyond the new ingestion ID")
        run("forecast", "-m", "enterpriseiq.forecast", "--output", output / "benchmark.json")
        forecast = json.loads((output / "benchmark.json").read_bytes())
        if forecast != json.loads((ROOT / "reports/e5/benchmark.json").read_bytes()):
            raise RuntimeError("Forecast benchmark differs from the frozen release")
        builds = json.loads((warehouse / "dbt_build_results.json").read_bytes())["results"]
        summary = {"status":"PASS", "database":"isolated disposable PostgreSQL 17",
                   "python":platform.python_version(), "platform":platform.system(), "regression":counts,
                   "dbt_results":dict(Counter(r["status"] for r in builds)), "reconciliation":reconciliation["checks"],
                   "management_report":"matches E4 with the new load ID", "forecast":"matches frozen benchmark",
                   "elapsed_seconds":times}
    finally:
        subprocess.run(["docker", "stop", container], check=True, stdout=subprocess.DEVNULL)
    (output / "summary.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
