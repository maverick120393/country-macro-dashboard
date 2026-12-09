from pathlib import Path

import pandas as pd
import pytest

from dashboard.charts import fiscal_chart, gdp_average, gdp_chart, inflation_chart
from dashboard.components import SeriesState, number, pill_tone, release_status

DATA = Path(__file__).resolve().parents[1] / "data/processed"


def test_gdp_reference_is_full_history_and_excludes_two_fiscal_years():
    rows = pd.read_csv(DATA / "gdp.csv", parse_dates=["date"])
    expected = rows.loc[~rows.fiscal_quarter.str.contains("FY2020-21|FY2021-22")].value.mean()
    assert gdp_average(rows) == pytest.approx(expected)
    for window in ("5Y", "10Y", "Max"):
        fig = gdp_chart(rows, window)
        assert fig.data[0].type == "bar"
        assert any(shape.y0 == pytest.approx(expected) for shape in fig.layout.shapes if shape.type == "line")
        assert sum(a.text == "COVID base effects" for a in fig.layout.annotations) == 1


def test_inflation_target_and_direct_labels():
    fig = inflation_chart(pd.read_csv(DATA / "cpi.csv"), "Max")
    assert any(s.type == "rect" and (s.y0, s.y1) == (2, 6) for s in fig.layout.shapes)
    assert any(s.y0 == s.y1 == 4 for s in fig.layout.shapes)
    assert {"Headline", "Core", "RBI target 4% (2–6%)"} <= {a.text for a in fig.layout.annotations}
    assert not fig.layout.showlegend


def test_fiscal_projection_boundary_matches_source():
    data = pd.read_csv(DATA / "weo.csv", parse_dates=["date"])
    rows = data.loc[data.series.eq("govt_debt")]
    boundary = rows.loc[rows.status.ne("actual")].date.min()
    assert any(s.x0 == boundary for s in fiscal_chart(rows, "5Y").layout.shapes)


def test_header_handles_partial_run_and_series_states(tmp_path):
    path = tmp_path / "log"
    path.write_text('{"status":"success","finished_at_utc":"2026-01-01T22:00:00Z"}\n'
                    '{"status":"partial","finished_at_utc":"2026-01-01T23:00:00Z","series":{"fx":{"error":"timeout"}}}\n'
                    '{"status":"failed","finished_at_utc":"2026-01-02T03:00:00Z","series":{}}\n')
    metadata = {"fx": {"frequency":"monthly", "retained_error":"timeout",
                       "validation":{"freshness_anchor":"2025-12-31"}},
                "cpi":{"frequency":"monthly", "validation":{"freshness_anchor":"2025-06-30"}}}
    stamp, run, states = release_status(metadata, path, as_of="2026-01-02")
    assert stamp == pd.Timestamp("2026-01-01T23:00:00Z")
    assert stamp.tz_convert("Asia/Kolkata").day == 2
    assert stamp.tz_convert("America/Chicago").day == 1
    assert run["status"] == "failed"
    assert states["fx"].label == "Retry pending"
    assert states["cpi"].label == "Stale"
    _, _, later = release_status(metadata, path, as_of="2026-04-01")
    assert later["fx"].stale and later["fx"].retry_pending
    assert number(-1.234, 1) == "−1.2"


@pytest.mark.parametrize(("status", "stale", "pending", "tone"), [
    ("success", False, False, "green"),
    ("partial", False, True, "green"),
    ("partial", True, True, "amber"),
    ("success", True, False, "amber"),
    ("failed", False, False, "amber"),
])
def test_refresh_pill_tracks_staleness_and_failure(status, stale, pending, tone):
    assert pill_tone(status, {"yield": SeriesState(stale, pending)}) == tone
