import gzip
import json
from pathlib import Path

import pytest

from pipeline.sources.rbi import build_repo, handbook_rates, resolution_rate


def test_handbook_reads_repo_column_and_skips_other_policy_changes():
    source = (Path(__file__).parent / "fixtures/rbi_policy_table.html").read_text()
    assert handbook_rates(source) == {"2011-10-25": 8.5, "2012-04-17": 8.0}
    with pytest.raises(ValueError, match="header"):
        handbook_rates(source.replace("Reverse Repo", "Unknown"))


def test_archived_resolutions_and_handbook():
    file = Path(__file__).resolve().parents[1] / "data/raw/repo.json.gz"
    docs = json.loads(gzip.decompress(file.read_bytes()))
    frame = build_repo(docs).observations.set_index("date")
    assert frame.value["2026-10-07"] == 5.5
    assert frame.value["2026-12-04"] == 6.0
    assert frame.value["2008-06-12"] == 8.0


def test_resolution_rejects_unrelated_html():
    with pytest.raises(ValueError):
        resolution_rate("<p>Archive unavailable.</p>")


def test_handbook_yield_ten_year_row_and_partial_fiscal_year():
    from pipeline.sources.rbi import parse_yield

    fixture = (Path(__file__).parent / "fixtures/rbi_yield.html").read_text()
    assert parse_yield(fixture) == {
        "2026-04-30": 7.0796, "2026-05-31": 7.0267, "2026-06-30": 6.7362,
    }
    with pytest.raises(ValueError):
        parse_yield("<table></table>")


def test_yields_replay_with_january_in_previous_fiscal_year():
    from pipeline.sources.rbi import build_yield

    file = Path(__file__).resolve().parents[1] / "data/raw/india_10y.json.gz"
    frame = build_yield(json.loads(gzip.decompress(file.read_bytes()))).observations
    assert frame.set_index("date").at["2012-01-31", "value"] == 8.2878


def test_month_end_alignment():
    import pandas as pd
    from pipeline.transforms import monthly_policy, monthly_treasury

    dated = lambda rows: pd.DataFrame(rows, columns=["date", "value"])
    repo = dated([("2025-12-30", 5.), ("2026-02-02", 6.)])
    cpi = dated([("2026-01-01", 2.74)]).assign(series="cpi_headline_yoy")
    policy = monthly_policy(repo, cpi, "2026-03-05")
    assert list(policy.repo) == [5., 6.]
    assert policy.real_policy.iloc[0] == pytest.approx(2.26)
    assert pd.isna(policy.real_policy.iloc[1])
    rates = dated([("2026-01-29", 4.), ("2026-01-30", 4.1),
                   ("2026-01-31", None), ("2026-03-02", 4.2)])
    treasury = monthly_treasury(rates, "2026-03-05")
    assert list(treasury.index) == [pd.Timestamp("2026-01-31")]
    assert treasury.iloc[0].observed_on == pd.Timestamp("2026-01-30")
    assert treasury.iloc[0].value == 4.1


def test_fx_fixture_selects_usd_average_and_inverts_for_oil_units():
    import pandas as pd
    from pipeline.sources.rbi import parse_fx
    from pipeline.transforms import inr_oil_price
    fixture = (Path(__file__).parent / "fixtures/rbi_fx.html").read_text()
    assert parse_fx(fixture) == {"2012-01-01": 51.3392}
    with pytest.raises(ValueError, match="currency column"):
        parse_fx(fixture.replace("US Dollar", "Euro"))
    fx = pd.DataFrame({"date": ["2012-01-01"], "value": [51.3392]})
    oil = pd.DataFrame({"date": ["2012-01-01", "2012-02-01"], "value": [110.47, 117.67]})
    converted = inr_oil_price(oil, fx)
    assert list(converted.index) == ["2012-01-01"]
    assert converted.iloc[0] == pytest.approx(110.47 * 51.3392)


def test_recent_rbi_sources_reproduce_six_handbook_months():
    from pipeline.sources.rbi import build_fx, build_yield

    root = Path(__file__).resolve().parents[1] / "data/raw"
    for name, parse, series in (("fx", build_fx, "inr_per_usd"), ("india_10y", build_yield, "india_10y")):
        raw = json.loads(gzip.decompress((root / f"{name}.json.gz").read_bytes()))
        result = parse(raw)
        overlap = result.metadata[series]["overlap"]
        assert len(overlap["checks"]) == 6
        assert overlap["max_absolute_difference"] <= overlap["tolerance"] + 1e-10
        assert result.metadata[series]["latest_obs"] >= "2026-11-01"
        assert result.observations.loc[result.observations.date.str.startswith("2026-06"), "source_url"].item().endswith(
            "24030" if name == "fx" else "24003")


def test_incompatible_rbi_source_cannot_replace_history():
    from pipeline.sources.rbi import extend_history

    months = [f"2026-{m:02d}-01" for m in range(1, 7)]
    history = {m: (90., "handbook") for m in months}
    recent = {m: 90. for m in months}
    recent[months[2]] += .001
    with pytest.raises(ValueError, match="Incompatible"):
        extend_history(history, recent, "archive", months[0])
    assert all(v == (90., "handbook") for v in history.values())


def test_dbie_timeout_reopens_report_with_three_backoffs(monkeypatch):
    from playwright.sync_api import TimeoutError
    from pipeline.sources import rbi

    attempts = []
    waits = []
    def fetch():
        attempts.append(1)
        if len(attempts) < 4:
            raise TimeoutError("Report timed out")
        return [["published cells"]]
    monkeypatch.setattr(rbi, "_read_dbie_report", fetch)
    monkeypatch.setattr(rbi, "sleep", waits.append)
    timeouts = []
    assert rbi.fetch_dbie_yield(timeouts) == [["published cells"]]
    assert len(attempts) == 4 and waits == [5, 10, 20] and timeouts == [1, 2, 3]
