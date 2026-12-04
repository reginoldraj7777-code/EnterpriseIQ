"""Optional portfolio figure from the release evidence (matplotlib 3.10.9)."""
from datetime import date
import json
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
folder = ROOT / "reports/e5"
study = json.loads((folder / "benchmark.json").read_bytes())
rows = [r for r in study["folds"] if r["phase"] == "test"]
dates = [date.fromisoformat(r["month"]) for r in rows]
model = study["model_selected_by_validation_mae"]

fig, ax = plt.subplots(figsize=(10.5, 4.5), layout="constrained")
ax.fill_between(dates, [r["lower"] for r in rows], [r["upper"] for r in rows],
                color="#dfebef", label="Nominal 90% interval")
ax.plot(dates, [r[model] for r in rows], color="#116d70", ls="--", label="Selected seasonal baseline")
ax.plot(dates, [r["actual"] for r in rows], color="#18364e", lw=2, marker=".", label="Observed")
ax.set_title("U.S. vehicle sales  |  One-month-ahead forecasts", loc="left", fontweight="bold")
ax.set_ylabel("Thousands of vehicles")
ax.legend(loc="upper left", ncol=3, frameon=False, fontsize=9)
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:,.0f}"))
ax.set_ylim(0, max(r["upper"] for r in rows)*1.13)
ax.grid(axis="y", alpha=.20)
ax.spines[["top", "right"]].set_visible(False)
fig.savefig(folder / "vehicle-sales.png", dpi=150)
