from pathlib import Path

import pandas as pd
import pytest

from pipeline.sources.ustreasury import API, build_treasury
from pipeline.transforms import yield_comparison


def test_published_june_month_end_spread_and_gross_ratio():
    doc = (Path(__file__).parent / "fixtures/treasury_june.xml").read_text()
    us = build_treasury({API + "2026": doc}, as_of="2026-07-01").observations
    assert us.iloc[0].value == 4.44
    assert us.iloc[0].observed_on == "2026-06-30"
    india = pd.DataFrame({"date": ["2026-06-30"], "value": [6.7362]})
    result = yield_comparison(india, us).iloc[0]
    assert result.spread == pytest.approx(2.2962)
    assert result.ratio == pytest.approx(1.067362 / 1.0444)
