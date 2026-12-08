import json
from pathlib import Path

import pandas as pd
import pytest

from dashboard.charts import inflation_chart
from pipeline.sources.mospi import build_cpi, calendar_yoy, parse_cpi

FIXTURE = Path(__file__).parent / "fixtures/mospi_cpi_january.json"


def test_real_release_boundaries_and_published_values():
    observations = build_cpi(json.loads(FIXTURE.read_text())).observations
    headline = observations.query("series == 'cpi_headline_yoy'").set_index("date").value
    core = observations.query("series == 'cpi_core_yoy'").set_index("date").value
    assert headline.index.min() == "2012-01-01"
    assert headline.iloc[0] == 6.26
    assert core.index.min() == "2015-01-01"
    assert core.iloc[0] == pytest.approx(5.197280, abs=0.000001)
    assert core["2026-01-01"] == pytest.approx(3.654960, abs=0.000001)
    assert headline["2026-01-01"] == 2.74


def test_missing_month_cannot_shift_comparator():
    series = pd.Series([100., 120.], index=pd.to_datetime(["2020-01-01", "2021-02-01"]))
    assert calendar_yoy(series).isna().all()


@pytest.mark.parametrize("window", ["Max", "5Y", "10Y"])
def test_shared_axis_and_break(window):
    frame = build_cpi(json.loads(FIXTURE.read_text())).observations
    chart = inflation_chart(frame, window)
    headline, core = chart.data[0], chart.data[2]
    assert list(headline.x) == list(core.x)
    assert not core.connectgaps
    assert any(s.line.dash == "dash" and s.x0 == pd.Timestamp("2026-01-01") for s in chart.layout.shapes)
    if window == "Max":
        assert pd.isna(core.y[0])
        assert headline.x[0] == pd.Timestamp("2012-01-01")


def test_reject_wrong_geography():
    payload = json.loads(FIXTURE.read_text())
    row = next(r for p in payload.values() for r in p["data"] if "sector" in r)
    row["sector"] = "Rural"
    with pytest.raises(ValueError, match="geography"):
        parse_cpi(payload)
