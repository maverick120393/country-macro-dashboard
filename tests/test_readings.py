import json

import pandas as pd
import pytest

from dashboard.readings import DATA, build, inflation_reading, oil_reading, snapshot, trade_reading


@pytest.mark.parametrize("value,expected", [(2, "within"), (6, "within"), (1.99, "below"), (6.01, "above")])
def test_inclusive_tolerance_band(value, expected):
    assert expected in inflation_reading(value)


def test_snapshots_reproduce_every_rule_and_output():
    stored = (DATA / "readings.json").read_text()
    assert snapshot() == stored
    assert len(json.loads(stored)) == 10
    assert all(set(v) == {"as_of", "rule", "output"} for v in json.loads(stored).values())


def test_trade_requires_two_complete_calendar_years():
    frame = pd.read_csv(DATA / "trade.csv", parse_dates=["date"])
    values = frame.loc[frame.series.eq("trade_balance")].set_index("date").value
    last_two_years = values.iloc[-24:]
    assert trade_reading(last_two_years) == trade_reading(values)
    assert "24 consecutive" in trade_reading(values.drop(last_two_years.index[2]))


def test_oil_comparison_requires_prior_calendar_month():
    frame = pd.read_csv(DATA / "oil.csv", parse_dates=["date"]).set_index("date")
    assert "unavailable" in oil_reading(frame.value.drop(frame.index[-2]), "dollar")


def test_debt_rule_uses_exact_five_year_actual_comparator():
    tables = {f.stem: pd.read_csv(f, parse_dates=["date"]) for f in DATA.glob("*.csv")}
    debt = tables["weo"]
    actual = debt.loc[debt.series.eq("govt_debt") & debt.status.eq("actual")]
    comparator = actual.date.max() - pd.DateOffset(years=5)
    tables["weo"] = debt.loc[~(debt.series.eq("govt_debt") & debt.date.eq(comparator))]
    result = build(tables)["govt_debt"]
    assert result["as_of"] == actual.date.max().date().isoformat()
    assert "unavailable" in result["output"]
