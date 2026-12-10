"""Pure descriptive change calculations for labor market indicators."""
from __future__ import annotations

import pandas as pd
from .pipeline import VALUE_COLUMNS, normalize


def with_changes(frame: pd.DataFrame) -> pd.DataFrame:
    """Monthly/annual changes cannot bridge missing calendar observations."""
    df = normalize(frame).copy()
    df["date"] = pd.to_datetime(df["month"] + "-01")
    calendar = pd.date_range(df["date"].min(), df["date"].max(), freq="MS")
    df = df.set_index("date").reindex(calendar)
    df.index.name = "date"
    df["month"] = df.index.strftime("%Y-%m")
    for metric in VALUE_COLUMNS:
        df[f"{metric}_mom"] = df[metric].diff()
        df[f"{metric}_yoy_pct"] = (df[metric] / df[metric].shift(12) - 1) * 100
    return df.reset_index().rename(columns={"index": "date"})


def last_month_delta(frame: pd.DataFrame, metric: str) -> tuple[float | None, float | None, str | None]:
    """Return last available value and adjacent-month change, or None."""
    if metric not in VALUE_COLUMNS:
        raise KeyError(metric)
    df = with_changes(frame)
    valid = df.dropna(subset=[metric])
    if valid.empty:
        return None, None, None
    row = valid.iloc[-1]
    delta = row[f"{metric}_mom"]
    return float(row[metric]), float(delta) if pd.notna(delta) else None, str(row["month"])
