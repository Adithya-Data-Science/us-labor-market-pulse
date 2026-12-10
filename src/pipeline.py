"""BLS API collection, validation, and revision-aware monthly updates.

Run using python -m src.pipeline.
Streamlit reads saved CSVs and never fetches data on page load.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import requests

SERIES = {
    "CES0000000001": ("total_nonfarm_employment_thousands", "Thousands of jobs"),
    "LNS14000000": ("unemployment_rate_percent", "Percent"),
    "LNS11300000": ("labor_force_participation_rate_percent", "Percent"),
    "LNS12300000": ("employment_population_ratio_percent", "Percent"),
    "CES0500000003": ("avg_hourly_earnings_total_private_usd", "USD per hour"),
}
VALUE_COLUMNS = [value[0] for value in SERIES.values()]
DATA_COLUMNS = ["month", *VALUE_COLUMNS]
API_V1 = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
API_V2 = "https://api.bls.gov/publicAPI/v2/timeseries/data/"


def fetch_bls(start_year: int, end_year: int, *, api_key: str | None = None,
              session: Any = None) -> dict:
    """Request five official BLS series for up to ten years."""
    if end_year < start_year or end_year - start_year > 9:
        raise ValueError("Specify at most ten calendar years")
    payload = {
        "seriesid": list(SERIES),
        "startyear": str(start_year),
        "endyear": str(end_year),
    }
    if api_key:
        payload["registrationkey"] = api_key
    client = session if session is not None else requests
    response = client.post(API_V2 if api_key else API_V1, json=payload, timeout=45)
    response.raise_for_status()
    body = response.json()
    if body.get("status") != "REQUEST_SUCCEEDED":
        raise RuntimeError(f"BLS API failed: {body.get('message', body.get('status'))}")
    series = body.get("Results", {}).get("series", [])
    if not isinstance(series, list) or not series:
        raise RuntimeError("BLS response has no series")
    missing = set(SERIES) - {item.get("seriesID") for item in series}
    if missing:
        raise RuntimeError(f"BLS response missing series: {sorted(missing)}")
    return body


def parse_bls(body: dict) -> pd.DataFrame:
    """Transform monthly API records M01..M12 to a wide dataset."""
    observations = []
    for group in body["Results"]["series"]:
        sid = group["seriesID"]
        if sid not in SERIES:
            continue
        for obs in group.get("data", []):
            period = obs.get("period", "")
            if not re.fullmatch(r"M(?:0[1-9]|1[0-2])", period):
                continue  # M13 is annual average
            raw = str(obs.get("value", "")).replace(",", "").strip()
            if raw in {"", ".", "-"}:
                continue  # preserve missing values
            try:
                month = f"{int(obs['year']):04d}-{int(period[1:]):02d}"
                value = float(raw)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Bad BLS value for {sid}: {obs}") from exc
            observations.append((month, SERIES[sid][0], value))
    if not observations:
        raise RuntimeError("No monthly BLS observations returned")
    tall = pd.DataFrame(observations, columns=["month", "metric", "value"])
    if tall.duplicated(["month", "metric"]).any():
        raise ValueError("Duplicate BLS series-month observations")
    wide = tall.pivot(index="month", columns="metric", values="value").sort_index()
    wide = wide.reindex(columns=VALUE_COLUMNS).reset_index()
    wide.columns.name = None
    return normalize(wide)


def normalize(frame: pd.DataFrame) -> pd.DataFrame:
    """Validate dates, deduplicate and normalize data types without imputation."""
    if "month" not in frame:
        raise ValueError("Missing month column")
    frame = frame.copy()
    for metric in VALUE_COLUMNS:
        if metric not in frame:
            frame[metric] = float("nan")
    dates = frame["month"].astype(str)
    if frame["month"].isna().any() or not dates.str.fullmatch(r"\d{4}-(0[1-9]|1[0-2])").all():
        raise ValueError("month must be YYYY-MM")
    if frame["month"].duplicated().any():
        raise ValueError("Duplicate months")
    frame = frame[DATA_COLUMNS].sort_values("month").reset_index(drop=True)
    for metric in VALUE_COLUMNS:
        frame[metric] = pd.to_numeric(frame[metric], errors="raise")
    return frame


def combine(existing: pd.DataFrame, recent: pd.DataFrame) -> pd.DataFrame:
    """Replace previously published values with revisions, retain older history."""
    old = normalize(existing).set_index("month")
    new = normalize(recent).set_index("month")
    return normalize(new.combine_first(old).sort_index().reset_index())


def read_csv(path: Path) -> pd.DataFrame:
    return normalize(pd.read_csv(path, dtype={"month": str}))


def changed(old: pd.DataFrame | None, new: pd.DataFrame) -> bool:
    return old is None or not normalize(old).equals(normalize(new))


def run_update(data_path: Path, metadata_path: Path, *, now: datetime | None = None,
               api_key: str | None = None, session: Any = None) -> bool:
    """Refresh recent official data, write CSV only if observations changed."""
    now = now or datetime.now(timezone.utc)
    body = fetch_bls(now.year - 3, now.year, api_key=api_key, session=session)
    current = parse_bls(body)
    old = read_csv(data_path) if data_path.exists() else None
    full = combine(old, current) if old is not None else current
    if len(full) < 12:
        raise RuntimeError("Refusing to save fewer than 12 monthly observations")
    meta = json.loads(metadata_path.read_text(encoding="utf-8")) if metadata_path.exists() else {}
    modified = changed(old, full) or meta.get("data_origin") != "BLS Public Data API"
    if not modified:
        print("BLS data unchanged")
        return False
    data_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    full.to_csv(data_path, index=False, float_format="%.6f", na_rep="")
    metadata = {
        "data_origin": "BLS Public Data API",
        "endpoint": API_V2 if api_key else API_V1,
        "last_successful_change_utc": now.astimezone(timezone.utc).isoformat(),
        "latest_reference_month": full["month"].max(),
        "historical_months": len(full),
        "indicators": len(VALUE_COLUMNS),
        "notes": "BLS data are seasonally adjusted and may be revised. Official missing values are blank.",
    }
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Update labor market data from BLS API")
    parser.add_argument("--output", type=Path, default=Path("data/labor_market.csv"))
    parser.add_argument("--metadata", type=Path, default=Path("data/metadata.json"))
    args = parser.parse_args()
    run_update(args.output, args.metadata, api_key=os.getenv("BLS_API_KEY") or None)


if __name__ == "__main__":
    main()
