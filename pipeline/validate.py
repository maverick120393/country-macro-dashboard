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
    for key, rows in frame.groupby("series"):
        if key in BOUNDS:
            low, high = BOUNDS[key]
            values = pd.to_numeric(rows.value)
            bad = ~values.between(low, high)
            if bad.any():
                row = rows.loc[bad].iloc[0]
                raise ValueError(f"{key} outside [{low}, {high}] on {row.date}: {row.value}")
        if rows.units.nunique() != 1 or rows.frequency.nunique() != 1:
            raise ValueError(f"Inconsistent units or frequency for {key}")
    for name in ("series", "source", "units", "frequency", "transformation_notes"):
        if not frame[name].map(lambda s: isinstance(s, str) and bool(s.strip())).all():
            raise ValueError(f"Invalid {name}")
    if not frame["source_url"].str.startswith(("https://", "http://")).all():
        raise ValueError("Missing publisher URL")


# Bounds refer to these series' native units. Trade bounds apply to net trade only.
BOUNDS = {
    "cpi_core_yoy": (-5, 20), "cpi_headline_yoy": (-5, 20),
    "rbi_repo": (2, 12), "repo_month_end": (2, 12),
    "india_10y": (4, 12), "us_10y": (0, 8), "inr_per_usd": (40, 150),
    "trade_balance": (-60, 10), "trade_balance_12m": (-60, 10),
    "indian_basket_usd": (10, 200), "govt_debt": (30, 120), "gdp_yoy": (-30, 30),
}

# Minimum absolute changes worth reviewing, supplemented by the historical MAD.
JUMP_FLOOR = {
    "rbi_repo": 1., "repo_month_end": 1., "india_10y": 1., "us_10y": 1.,
    "yield_spread": 1., "yield_ratio": .01, "inr_per_usd": 4., "rer": 6.,
    "cpi_headline_yoy": 3., "cpi_core_yoy": 3., "real_policy": 3.,
    "indian_basket_usd": 20., "oil_inr": 1500., "govt_debt": 8., "fiscal_balance": 4.,
    "gdp_yoy": 8., "us_cpi_u": 4., "india_cpi_linked": 4.,
    "trade_export": 10., "trade_import": 14., "trade_balance": 12.,
    "trade_export_12m": 2., "trade_import_12m": 2., "trade_balance_12m": 2.,
}


LAG_DAYS = {"monthly": 65, "quarterly": 135, "annual": 225, "event": 120}


def is_overdue(frequency, anchor, as_of):
    age = pd.Timestamp(as_of).date() - pd.Timestamp(anchor).date()
    return age.days > LAG_DAYS[frequency]


def quality_flags(rows, as_of, vintage=None):
    """Review calendar gaps, robust outlier changes and time since the last completed period."""
    series = rows.series.iloc[0]
    frequency = rows.frequency.iloc[0]
    dates = pd.DatetimeIndex(rows.date)
    as_of = pd.Timestamp(as_of).normalize()
    periods = {"monthly": "M", "quarterly": "Q-MAR", "annual": "Y-MAR"}
    gaps = []
    steps = pd.Series(pd.to_numeric(rows.value).to_numpy(), index=dates).diff()
    anchor = dates[-1]
    if frequency in periods:
        observed = dates.to_period(periods[frequency])
        if observed.has_duplicates:
            raise ValueError(f"{series} contains multiple observations for one {frequency} period")
        missing = pd.period_range(observed[0], observed[-1], freq=periods[frequency]).difference(observed)
        gaps = list(missing.astype(str))
        # A delta across a data gap covers more than one period.
        steps = steps.where(pd.Series(observed.asi8, index=dates).diff() == 1)
        anchor = observed[-1].end_time.normalize()
    if frequency == "annual" and "status" in rows and (rows.status != "actual").any():
        if vintage is None:
            raise ValueError("Fiscal freshness requires the publication vintage")
        anchor = pd.Timestamp(vintage).tz_localize(None).normalize()
    days = (as_of - anchor).days
    stale = is_overdue(frequency, anchor, as_of)
    median = steps.median() if steps.notna().any() else 0.
    mad = (steps - median).abs().median() if steps.notna().any() else 0.
    limit = max(JUMP_FLOOR.get(series, 0.), 6 * 1.4826 * mad)
    jumps = [d.date().isoformat() for d in steps.index[(steps - median).abs() > limit]]
    return {"stale": bool(stale), "age_days": days, "freshness_anchor": anchor.date().isoformat(),
            "missing_periods": gaps, "jump_dates": jumps}


def audit_release(data_dir, as_of):
    import gzip
    import json

    from hashlib import sha256

    manifest = json.loads(gzip.decompress((data_dir / "raw/derived.json.gz").read_bytes()))
    for name, expected in manifest.items():
        if sha256((data_dir / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Derived observations require rebuilding after a change to {name}")
    metadata = json.loads((data_dir / "metadata.json").read_text())
    weo = json.loads(gzip.decompress((data_dir / "raw/weo.json.gz").read_bytes()))
    seen = set()
    for path in sorted((data_dir / "processed").glob("*.csv")):
        frame = pd.read_csv(path)
        validate(frame)
        for series, rows in frame.groupby("series"):
            if series in seen:
                raise ValueError(f"Series appears in more than one release file: {series}")
            seen.add(series)
            meta = metadata[series]
            if (len(rows), rows.date.min(), rows.date.max()) != (meta["rows"], meta["first_obs"], meta["latest_obs"]):
                raise ValueError(f"Coverage metadata mismatch for {series}")
            vintage = None
            if series in ("govt_debt", "fiscal_balance"):
                key = "GGXWDG_NGDP" if series == "govt_debt" else "GGXCNL_NGDP"
                vintage = weo["metadata"][key]["PUBLICATION_DATE"]
            meta["validation"] = quality_flags(rows, as_of, vintage)
            meta["validation"]["checked_on"] = str(pd.Timestamp(as_of).date())
    if seen != metadata.keys():
        raise ValueError("Metadata and processed series differ")
    return metadata


if __name__ == "__main__":
    import argparse
    from datetime import datetime, timezone
    import json
    from pathlib import Path
    from tempfile import NamedTemporaryFile

    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", default=datetime.now(timezone.utc).date().isoformat())
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / "data"
    report = audit_release(root, args.as_of)
    if args.write:
        with NamedTemporaryFile(mode="w", dir=root, delete=False) as out:
            json.dump(report, out, indent=2, sort_keys=True)
            out.write("\n")
        Path(out.name).replace(root / "metadata.json")
    for name, meta in report.items():
        flags = meta["validation"]
        print(f"{name:22} {meta['rows']:4} rows  {len(flags['missing_periods']):2} gaps  "
              f"{len(flags['jump_dates']):2} jumps  stale={flags['stale']}")
