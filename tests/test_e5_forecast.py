from datetime import date
from math import sqrt

import pytest

from enterpriseiq.forecast import SERIES, evaluate, next_month, predict, read_history, scores


def test_seasonality_and_calendar_alignment():
    values = list(range(10, 22)) * 4
    for offset in range(12):
        history = values[:36 + offset]
        result = predict(history)
        assert result["seasonal_naive"] == values[len(history)]
        assert result["seasonal_level"] == pytest.approx(values[len(history)])
    assert next_month(date(2024, 12, 1)) == date(2025, 1, 1)


def test_metrics_are_calculated_from_out_of_sample_errors():
    result = scores([{"actual": 10, "m": 14}, {"actual": 20, "m": 18}], "m")
    assert result == pytest.approx(dict(mae=3, rmse=sqrt(10), wape_pct=20, bias=1))


def test_test_shock_cannot_change_selection_calibration_or_own_forecast():
    dates, values = read_history(SERIES)
    a = evaluate(dates, values)
    shock = dates.index(date(2024, 1, 1))
    values[shock] *= 10
    b = evaluate(dates, values)
    assert a["metrics"]["selection"] == b["metrics"]["selection"]
    assert a["metrics"]["calibration"] == b["metrics"]["calibration"]
    assert a["model_selected_by_validation_mae"] == b["model_selected_by_validation_mae"]
    assert a["interval"]["radius"] == b["interval"]["radius"]
    for left, right in zip(a["folds"], b["folds"]):
        assert next_month(date.fromisoformat(left["origin"])).isoformat() == left["month"]
        if left["month"] < "2024-01-01":
            assert left == right
        if left["month"] == "2024-01-01":
            for key in ("last_month", "seasonal_naive", "seasonal_level", "lower", "upper"):
                assert left[key] == right[key]
            assert right["flag"]


@pytest.mark.parametrize("old,new", [
    ("2000-02-01", "2000-01-01"), ("2000-02-01", "2000-03-01"), ("2000-01-01", "2000-01-02"),
    ("thousand_vehicles", "amount"), ("2000-01-01,", "2000-01-01,NaN,"),
])
def test_bad_history_is_rejected(tmp_path, old, new):
    path = tmp_path / "history.csv"
    path.write_text(SERIES.read_text().replace(old, new, 1))
    with pytest.raises(ValueError):
        read_history(path)
