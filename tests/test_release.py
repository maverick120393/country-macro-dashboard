import json
from pathlib import Path

import pandas as pd
import pytest

from pipeline.validate import BOUNDS, audit_release, quality_flags, validate

ROOT = Path(__file__).resolve().parents[1] / "data"
META = json.loads((ROOT / "metadata.json").read_text())


@pytest.fixture(scope="module")
def release():
    checked = {record["validation"]["checked_on"] for record in META.values()}
    assert len(checked) == 1
    return audit_release(ROOT, checked.pop())


@pytest.mark.parametrize("name", sorted(META))
def test_series_reproduces_committed_validation(name, release):
    assert release[name]["validation"] == META[name]["validation"]


@pytest.mark.parametrize("series,limits", BOUNDS.items())
def test_native_unit_bounds_fail_outside_and_include_endpoints(series, limits):
    rows = pd.read_csv(ROOT / "processed/gdp.csv").iloc[:2].copy()
    rows["series"] = series
    rows["value"] = limits
    validate(rows)
    rows.loc[rows.index[0], "value"] = limits[0] - 1
    with pytest.raises(ValueError, match="outside"):
        validate(rows)


def test_gap_jump_and_stale_flags_are_independent():
    dates = ["2025-01-01", "2025-02-01", "2025-03-01", "2025-04-01", "2025-06-01"]
    frame = pd.DataFrame({"date": dates, "value": [70., 70., 70., 76., 80.],
                          "series": "inr_per_usd", "frequency": "monthly"})
    flags = quality_flags(frame, "2025-10-01")
    assert flags["stale"] and flags["missing_periods"] == ["2025-05"]
    assert flags["jump_dates"] == ["2025-04-01"]
