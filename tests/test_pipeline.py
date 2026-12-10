"""Offline unit tests for the monthly data pipeline and calculations."""
from datetime import datetime, timezone
import json

import pandas as pd
import pytest

from src.pipeline import (SERIES, VALUE_COLUMNS, fetch_bls, parse_bls, normalize,
                          combine, run_update, read_csv, changed)
from src.analytics import with_changes, last_month_delta


def make_response(months=("2025-09", "2025-10", "2025-11"), n=5):
    groups = []
    for i, sid in enumerate(list(SERIES)[:n]):
        values = []
        for month in months:
            if month == "2025-10" and sid.startswith("LNS"):
                continue
            year, num = month.split("-")
            values.append({"year": year, "period": f"M{num}", "value": str(100 + i * 10 + int(num))})
        values.append({"year": "2025", "period": "M13", "value": "999"})
        groups.append({"seriesID": sid, "data": values})
    return {"status": "REQUEST_SUCCEEDED", "Results": {"series": groups}}


def test_five_series_and_dates():
    frame = parse_bls(make_response())
    assert len(frame) == 3
    assert frame.columns.tolist() == ["month", *VALUE_COLUMNS]
    assert frame["month"].tolist() == ["2025-09", "2025-10", "2025-11"]
    assert frame.loc[1, VALUE_COLUMNS[0]] == 110
    assert pd.isna(frame.loc[1, VALUE_COLUMNS[1]])


def test_annual_average_is_excluded():
    frame = parse_bls(make_response(("2025-11",)))
    assert len(frame) == 1
    assert frame.loc[0, VALUE_COLUMNS[0]] == 111


def test_duplicate_observations_rejected():
    body = make_response()
    body["Results"]["series"][0]["data"].append({"year": "2025", "period": "M09", "value": "200"})
    with pytest.raises(ValueError, match="Duplicate"):
        parse_bls(body)


def test_revisions_and_idempotency():
    previous = parse_bls(make_response(("2025-09", "2025-10")))
    recent = parse_bls(make_response(("2025-10", "2025-11")))
    recent.loc[recent.month == "2025-10", VALUE_COLUMNS[0]] = 777.0
    combined = combine(previous, recent)
    assert len(combined) == 3
    assert combined.loc[combined.month == "2025-10", VALUE_COLUMNS[0]].iloc[0] == 777
    assert pd.isna(combined.loc[combined.month == "2025-10", VALUE_COLUMNS[1]].iloc[0])
    assert not changed(combined, combine(combined, recent))


def test_no_missing_month_bridge():
    calculated = with_changes(parse_bls(make_response()))
    assert pd.isna(calculated.loc[calculated.month == "2025-11", f"{VALUE_COLUMNS[1]}_mom"].iloc[0])
    assert calculated.loc[calculated.month == "2025-11", f"{VALUE_COLUMNS[0]}_mom"].iloc[0] == 1


def test_invalid_dates_and_duplicates():
    with pytest.raises(ValueError):
        normalize(pd.DataFrame({"month": ["2025-13"]}))
    with pytest.raises(ValueError):
        normalize(pd.DataFrame({"month": ["2025-11", "2025-11"]}))


class FakeResponse:
    def __init__(self, body, status=200):
        self.body = body
        self.status = status

    def raise_for_status(self):
        if self.status >= 400:
            raise RuntimeError("HTTP failure")

    def json(self):
        return self.body


class FakeSession:
    def __init__(self, body):
        self.body = body
        self.calls = []

    def post(self, url, json, timeout):
        self.calls.append((url, json, timeout))
        return FakeResponse(self.body)


def test_official_bls_endpoint():
    session = FakeSession(make_response())
    assert fetch_bls(2024, 2026, session=session)["status"] == "REQUEST_SUCCEEDED"
    assert session.calls[0][0].startswith("https://api.bls.gov/publicAPI/v1/")
    assert len(session.calls[0][1]["seriesid"]) == 5


def test_invalid_api_status_raises():
    session = FakeSession({"status": "REQUEST_FAILED", "message": ["Example outage"]})
    with pytest.raises(RuntimeError):
        fetch_bls(2024, 2026, session=session)


def test_run_update_reproducible(tmp_path):
    csv_path = tmp_path / "data.csv"
    meta_path = tmp_path / "metadata.json"
    months = tuple(f"2025-{month:02d}" for month in range(1, 13))
    session = FakeSession(make_response(months))
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    assert run_update(csv_path, meta_path, now=now, session=session)
    old_csv = csv_path.read_bytes()
    old_meta = meta_path.read_bytes()
    assert not run_update(csv_path, meta_path, now=now, session=session)
    assert csv_path.read_bytes() == old_csv
    assert meta_path.read_bytes() == old_meta
    assert len(read_csv(csv_path)) == 12
    assert json.loads(old_meta)["data_origin"] == "BLS Public Data API"


def test_last_month_delta_ignores_gap():
    value, delta, month = last_month_delta(parse_bls(make_response()), VALUE_COLUMNS[1])
    assert month == "2025-11" and value is not None and delta is None


def test_historical_csv_preserves_gap():
    from pathlib import Path
    data = read_csv(Path(__file__).resolve().parents[1] / "data" / "labor_market.csv")
    assert len(data) >= 24
    assert len(data.columns) == 6
    oct_2025 = data.loc[data.month == "2025-10"].iloc[0]
    assert pd.notna(oct_2025[VALUE_COLUMNS[0]])
    for metric in VALUE_COLUMNS[1:4]:
        assert pd.isna(oct_2025[metric])
