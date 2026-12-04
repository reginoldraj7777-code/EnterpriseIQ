"""Regression cases discovered by the independent E1 audit."""

import json

import pytest

from enterpriseiq.contracts import Config
from enterpriseiq.pipeline import DataRejected, ingest


def test_source_path_is_directory_produces_rejection_report(source, tmp_path):
    folder, _ = source
    target = folder / "orders.csv"
    target.unlink()
    target.mkdir()
    output = tmp_path / "rejected"
    with pytest.raises(DataRejected):
        ingest(folder, output, Config())
    report = json.loads((output / "data_quality.json").read_text())
    assert report["status"] == "REJECTED"
    assert any(issue["code"] == "source_read" for issue in report["issues"])
    assert "orders.csv" not in report["source_sha256"]
    assert not (output / "enterpriseiq.sqlite").exists()
