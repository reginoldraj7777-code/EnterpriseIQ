from decimal import Decimal
import pytest

from enterpriseiq import decision_report
from enterpriseiq.investigation import cap_scenario, cost_at_baseline_rates, investigate

JAN, FEB = "2026-01", "2026-02"


@pytest.fixture
def snapshot():
    # Two units at €100 per month, one returned in February. No restock on that return.
    base = dict(period=JAN, order_item_id="L1", order_id="O1", currency="EUR", product="Kit",
                segment="consumer", region="North", channel="Web", promotion="No offer",
                sold_quantity=2, returned_quantity=0, restocked_quantity=0, unit_price_cents=10000,
                unit_cost_cents=6000, unit_discount_cents=0, gross_sales_cents=20000, discounts_cents=0,
                refunds_cents=0, net_revenue_cents=20000, cogs_cents=12000, gross_profit_cents=8000)
    current = dict(base, period=FEB, order_item_id="L2", order_id="O2", unit_cost_cents=7000,
                   unit_discount_cents=1500, returned_quantity=1, promotion="Promoted",
                   refunds_cents=8500, discounts_cents=3000, cogs_cents=14000,
                   net_revenue_cents=8500, gross_profit_cents=-5500)
    control = dict(order_count=1, sold_quantity=2, returned_quantity=0, gross_sales_cents=20000,
                   net_revenue_cents=20000, cogs_cents=12000, gross_profit_cents=8000,
                   discounts_cents=0, refunds_cents=0)
    controls = {JAN: control, FEB: dict(control, returned_quantity=1, net_revenue_cents=8500,
                                        cogs_cents=14000, gross_profit_cents=-5500, discounts_cents=3000,
                                        refunds_cents=8500)}
    return [base, current], controls


def test_bridge_and_all_drilldowns_tie(snapshot):
    report = investigate(*snapshot, JAN, FEB, {"region":"North"}, 10, 10)
    assert report["bridge"] == dict(gross_sales_cents=0, discounts_cents=-3000, refunds_cents=-8500, cogs_cents=-2000)
    assert report["repriced_cogs"] == 12000
    for members in report["drilldowns"].values():
        assert sum(m["profit_delta_cents"] for m in members) == -13500
        assert sum(m["margin_contribution_pp"] for m in members) == pytest.approx(Decimal(-550000) / 8500 - 40)
    assert len(report["drilldowns"]["promotion"]) == 2


def test_scenario_reprices_refunds_and_stresses_only_affected_lines(snapshot):
    old, promoted = snapshot[0]
    flat = cap_scenario([old, promoted], 10, 0)
    stressed = cap_scenario([old, promoted], 10, 10)
    assert flat["affected_units"] == 2
    assert flat["net_revenue_cents"] == 29000
    assert flat["uplift_cents"] == 500
    assert stressed["gross_profit_cents"] == 8000 + Decimal("0.9") * (9000 - 14000)
    assert cap_scenario([promoted], 100, 100)["uplift_cents"] == 0
    assert cap_scenario([promoted], 10, 100)["margin_pct"] is None


def test_restock_and_missing_comparable_cost(snapshot):
    old, new = snapshot[0]
    assert cost_at_baseline_rates([old], [dict(new, restocked_quantity=1)]) == 6000
    assert cost_at_baseline_rates([old], [dict(new, product="New")]) is None
    assert cost_at_baseline_rates([old, dict(old, unit_cost_cents=7000)], [new]) is None


@pytest.mark.parametrize("problem", ["duplicate", "refund", "mart", "dimension", "empty", "months", "cap", "loss"])
def test_invalid_inputs_fail_closed(snapshot, problem):
    rows, controls = snapshot
    if problem == "duplicate":
        rows.append(rows[0])
    elif problem == "refund":
        rows[1]["refunds_cents"] += 1
    elif problem == "mart":
        controls[FEB]["order_count"] += 1
    elif problem == "dimension":
        rows[0]["region"] = None
    with pytest.raises(ValueError):
        investigate(rows, controls, JAN, JAN if problem == "months" else FEB,
                    {"region":"East"} if problem == "empty" else {}, 101 if problem == "cap" else 10,
                    -1 if problem == "loss" else 10)


def test_cli_export_and_failed_retry_preserves_previous_report(snapshot, monkeypatch, tmp_path):
    monkeypatch.setattr(decision_report, "read_warehouse", lambda *_: (*snapshot, {"as_of":"2026-03-15","load_id":"test"}))
    args = ["--output-dir", str(tmp_path), "--region", "North"]
    decision_report.main(args)
    report = tmp_path / "decision_report.md"
    original = report.read_bytes()
    assert "region = North" in original.decode()
    assert "−€55.00" in original.decode()
    decision_report.main(args)
    assert report.read_bytes() == original
    with pytest.raises(SystemExit) as exc:
        decision_report.main(args + ["--channel","Store"])
    assert exc.value.code == 2 and report.read_bytes() == original
