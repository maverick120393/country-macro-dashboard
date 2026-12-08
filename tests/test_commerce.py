from pathlib import Path

import pandas as pd
import pytest

from pipeline.sources.commerce import parse_report

FIXTURE = Path(__file__).parent / "fixtures/commerce_import_jan2012.html"


def test_publisher_table_has_two_comparable_fiscal_year_totals():
    totals = parse_report(FIXTURE.read_text(), pd.Period("2012-01", "M"))
    assert totals == {pd.Period("2011-01", "M"): 302528.76, pd.Period("2012-01", "M"): 406820.28}


def test_trade_wrong_month_and_currency_fail():
    with pytest.raises(ValueError, match="period"):
        parse_report(FIXTURE.read_text(), pd.Period("2012-02", "M"))
    with pytest.raises(ValueError, match="currency"):
        parse_report(FIXTURE.read_text().replace("US$ Millions", "Rupees"), pd.Period("2012-01", "M"))


def test_archived_trade_flows_reset_in_april_and_use_twelve_calendar_months():
    import gzip
    import json
    from pipeline.sources.commerce import build_trade

    raw = Path(__file__).resolve().parents[1] / "data/raw/trade.json.gz"
    frame = build_trade(json.loads(gzip.decompress(raw.read_bytes()))).observations
    wide = frame.pivot(index="date", columns="series", values="value")
    assert wide.loc["2012-01-01", "trade_export"] == pytest.approx(25.37905)
    assert wide.loc["2012-01-01", "trade_import"] == pytest.approx(42.95247)
    assert wide.loc["2012-04-01", "trade_export"] == pytest.approx(23.79186)
    assert wide.trade_balance_12m.first_valid_index() == "2011-01-01"
    assert wide.trade_balance_12m.iloc[11] == pytest.approx(wide.trade_balance.iloc[:12].mean())
    assert (wide.trade_balance - (wide.trade_export - wide.trade_import)).abs().max() < 1e-10
