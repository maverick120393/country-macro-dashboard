import gzip
import json
from pathlib import Path

import pandas as pd
import pytest

from dashboard.charts import oil_chart
from pipeline.sources.ppac import WORKBOOK, build_oil, parse_history


def test_original_xlsx_preserves_price_precision_and_fy_metadata():
    prices, ratios = parse_history(WORKBOOK)
    assert len(prices) == 312
    assert round(prices[pd.Period("2012-01", "M")], 2) == 110.47
    assert prices[pd.Period("2025-04", "M")] == float("67.724946524999993")
    assert prices[pd.Period("2026-03", "M")] == 113.49
    assert "38.98:61.02" in ratios["2025-26"]


def test_monthly_public_table_joins_workbook_and_omits_partial_month():
    raw = Path(__file__).resolve().parents[1] / "data/raw/oil.json.gz"
    payload = json.loads(gzip.decompress(raw.read_bytes()))
    frame = build_oil(payload, as_of="2026-12-08").observations
    prices = frame.set_index("date").value
    assert prices["2026-04-01"] == 114.48
    assert prices["2026-11-01"] == 93.28
    assert "2026-12-01" not in prices
    chart = oil_chart(frame, "Max")
    assert chart.data[0].x[0] == pd.Timestamp("2012-01-01")
    assert any(s.x0 == pd.Timestamp("2026-03-01") for s in chart.layout.shapes)
    with pytest.raises(ValueError, match="Gap"):
        build_oil({})
