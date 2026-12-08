"""Course arithmetic and fiscal boundaries independent of the current release."""

import pandas as pd
import pytest

from pipeline.sources.mospi import calendar_yoy, fiscal_quarter
from pipeline.transforms import yield_comparison


def test_yoy_uses_same_month_last_year_even_when_intervening_months_are_absent():
    series = pd.Series([120., 126.], index=pd.to_datetime(["2023-06-01", "2024-06-01"]))
    result = calendar_yoy(series)
    assert result.dropna().iloc[0] == pytest.approx(5.)
    assert len(result.dropna()) == 1


@pytest.mark.parametrize("date,label", [("2024-03-31", "Q4 FY2023-24"), ("2024-04-01", "Q1 FY2024-25")])
def test_fiscal_year_rollover(date, label):
    assert fiscal_quarter(date) == label


def test_spread_and_ratio_use_common_months_and_decimal_yields():
    india = pd.DataFrame({"date": ["2024-02-29","2024-03-31"], "value": [5.,6.]})
    us = pd.DataFrame({"date": ["2024-03-31","2024-04-30"], "value": [4.,3.]})
    result = yield_comparison(india, us)
    assert list(result.index) == ["2024-03-31"]
    assert result.spread.item() == pytest.approx(2.)
    assert result.ratio.item() == pytest.approx(1.06 / 1.04)
