"""One-month-ahead walk-forward benchmark on an isolated public sales series."""
import argparse
import csv
from datetime import date
import hashlib
import json
from math import ceil, isfinite, sqrt
from pathlib import Path
from statistics import mean, median
import tempfile
import os

ROOT = Path(__file__).resolve().parents[2]
SERIES = ROOT / "data/e5/TOTALNSA.csv"
MODELS = ("last_month", "seasonal_naive", "seasonal_level")


def next_month(month):
    return date(month.year + (month.month == 12), month.month % 12 + 1, 1)


def read_history(path):
    dates, values = [], []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["month", "thousand_vehicles"]:
            raise ValueError("Expected month and thousand_vehicles columns")
        for row in reader:
            month = date.fromisoformat(row["month"])
            value = float(row["thousand_vehicles"])
            if month.day != 1 or (dates and month != next_month(dates[-1])):
                raise ValueError("Expected unique consecutive first-of-month observations")
            if None in row or not isfinite(value) or value <= 0:
                raise ValueError("Expected a finite positive monthly vehicle count")
            dates.append(month)
            values.append(value)
    if not dates or dates[0] != date(2000, 1, 1) or dates[-1] != date(2025, 12, 1):
        raise ValueError("This benchmark requires the fixed January 2000–December 2025 sample")
    return dates, values


def predict(history):
    """Estimate factors over three complete annual cycles, then update the recent level."""
    if len(history) < 36:
        raise ValueError("At least 36 prior months are required")
    window = history[-36:]
    cycles = [window[i:i+12] for i in (0, 12, 24)]
    levels = [mean(cycle) for cycle in cycles]
    # Position zero aligns with the next target month, regardless of the calendar origin.
    factors = [median(cycle[i] / level for cycle, level in zip(cycles, levels)) for i in range(12)]
    local_level = mean(window[i] / factors[i] for i in (-3, -2, -1))
    return dict(last_month=history[-1], seasonal_naive=history[-12], seasonal_level=local_level * factors[0])


def scores(rows, model):
    errors = [r[model] - r["actual"] for r in rows]
    return {"mae": mean(map(abs, errors)), "rmse": sqrt(mean(e * e for e in errors)),
            "wape_pct": 100 * sum(map(abs, errors)) / sum(r["actual"] for r in rows),
            "bias": mean(errors)}


def evaluate(dates, values):
    folds = []
    for i, month in enumerate(dates):
        if month.year < 2015:
            continue
        phase = "selection" if month.year < 2020 else "calibration" if month.year < 2023 else "test"
        folds.append({"origin": dates[i-1].isoformat(), "month": month.isoformat(), "phase": phase,
                      **predict(values[:i]), "actual": values[i]})
    metrics = {}
    for phase in ("selection", "calibration", "test"):
        subset = [r for r in folds if r["phase"] == phase]
        metrics[phase] = {m: scores(subset, m) for m in MODELS}
    winner = min(MODELS, key=lambda m: metrics["selection"][m]["mae"])
    # Fixed split-calibration absolute error radius, using only pre-test predictions.
    errors = sorted(abs(r["actual"] - r[winner]) for r in folds if r["phase"] == "calibration")
    radius = errors[ceil(0.90 * (len(errors) + 1)) - 1]
    test_rows = [r for r in folds if r["phase"] == "test"]
    flags = []
    for row in test_rows:
        row["lower"] = max(0, row[winner] - radius)
        row["upper"] = row[winner] + radius
        row["flag"] = not row["lower"] <= row["actual"] <= row["upper"]
        if row["flag"]:
            flags.append(row["month"])
    point = predict(values)[winner]
    return {"series": "TOTALNSA", "units": "thousand vehicles", "observations": len(values),
            "first_month": dates[0].isoformat(), "last_month": dates[-1].isoformat(), "horizon_months": 1,
            "model_selected_by_validation_mae": winner, "metrics": metrics,
            "interval": {"nominal_pct": 90, "radius": radius, "test_months": len(test_rows),
                         "covered": len(test_rows)-len(flags), "review_flags": flags},
            "next_from_archive": {"origin": dates[-1].isoformat(), "month": next_month(dates[-1]).isoformat(),
                                  "forecast": point, "lower": max(0, point-radius), "upper": point+radius},
            "folds": folds}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=SERIES)
    parser.add_argument("--output", type=Path, default=Path("artifacts/e5/benchmark.json"))
    args = parser.parse_args()
    dates, values = read_history(args.data)
    result = evaluate(dates, values)
    result["snapshot_sha256_lf"] = hashlib.sha256(args.data.read_text(encoding="utf-8").encode()).hexdigest()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=args.output.parent, delete=False) as tmp:
        tmp.write((json.dumps(result, indent=2, allow_nan=False) + "\n").encode())
    try:
        os.replace(tmp.name, args.output)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    winner = result["model_selected_by_validation_mae"]
    print(f"{winner} | test MAE {result['metrics']['test'][winner]['mae']:.3f} thousand vehicles | {args.output}")


if __name__ == "__main__":
    main()
