"""Re-run independent extracts and persist real dirty-input and reproducibility evidence."""

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import sys

from enterpriseiq.contracts import read_config
from enterpriseiq.pipeline import DataRejected, ingest, run
from enterpriseiq.sources import generate, source_hashes, write_json, write_sources


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("artifacts/verification"))
    args = parser.parse_args()
    project = Path(__file__).resolve().parents[1]
    config = read_config(project / "config/e1.toml")
    first, second = args.output / "fresh_a", args.output / "fresh_b"
    run(first, config)
    run(second, config)
    compared_files = ("run_manifest.json", "data_quality.json", "kpis.json", "kpis.md")
    checks = {name: (first / name).read_bytes() == (second / name).read_bytes() for name in compared_files}
    checks["source_hashes"] = source_hashes(first / "source") == source_hashes(second / "source")
    source_tables = generate(args.output / "fixture_base", config)
    cases = json.loads((project / "tests/fixtures/corruptions.json").read_text())
    dirty_results = []
    for case in cases:
        tables = deepcopy(source_tables)
        if case.get("action") == "duplicate":
            tables[case["table"]].append(deepcopy(tables[case["table"]][0]))
        else:
            tables[case["table"]][case.get("index", 0)][case["field"]] = case["value"]
        target = args.output / "dirty" / case["name"]
        write_sources(target / "source", tables)
        rejected = False
        try:
            ingest(target / "source", target, config)
        except DataRejected:
            rejected = True
        report = json.loads((target / "data_quality.json").read_text())
        codes = sorted({issue["code"] for issue in report["issues"]})
        dirty_results.append({"name": case["name"], "expected": case["expected"], "observed_codes": codes,
            "pass": rejected and case["expected"] in codes and not (target / "enterpriseiq.sqlite").exists()})
    kpis = json.loads((first / "kpis.json").read_text())["periods"]
    checks["revenue_increases"] = kpis[1]["net_revenue_cents"] > kpis[0]["net_revenue_cents"]
    checks["gross_margin_declines"] = float(kpis[1]["gross_margin_pct"]) < float(kpis[0]["gross_margin_pct"])
    passed = all(checks.values()) and all(case["pass"] for case in dirty_results)
    summary = {"status": "PASS" if passed else "FAIL", "synthetic": True,
        "executed_at_utc": datetime.now(timezone.utc).isoformat(), "python": platform.python_version(),
        "checks": checks, "dirty_scenarios_passed": sum(case["pass"] for case in dirty_results),
        "dirty_scenarios_total": len(dirty_results), "dirty_scenarios": dirty_results}
    write_json(args.output / "verification.json", summary)
    print(json.dumps(summary, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
