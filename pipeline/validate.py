"""Structural checks shared by every publisher adapter."""

import math
import pandas as pd

COLUMNS = (
    "date", "series", "value", "units", "frequency", "source", "source_url",
    "transformation_notes",
)


def validate(frame: pd.DataFrame) -> None:
    missing = set(COLUMNS).difference(frame.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    if frame.empty or frame[list(COLUMNS)].isna().any().any():
        raise ValueError("Empty dataset or missing required field")
    dates = pd.to_datetime(frame["date"], format="%Y-%m-%d", errors="raise")
    if not dates.dt.strftime("%Y-%m-%d").equals(frame["date"]):
        raise ValueError("Dates must use YYYY-MM-DD")
    if frame.duplicated(["series", "date"]).any():
        raise ValueError("Duplicate series/date")
    if not dates.groupby(frame["series"]).agg(lambda s: s.is_monotonic_increasing).all():
        raise ValueError("Observations out of order")
    if not pd.to_numeric(frame["value"], errors="raise").map(math.isfinite).all():
        raise ValueError("Nonfinite observation")
    for name in ("series", "source", "units", "frequency", "transformation_notes"):
        if not frame[name].map(lambda s: isinstance(s, str) and bool(s.strip())).all():
            raise ValueError(f"Invalid {name}")
    if not frame["source_url"].str.startswith(("https://", "http://")).all():
        raise ValueError("Missing publisher URL")
