import json
from pathlib import Path

import pytest

from pipeline.sources.bls import API, build_cpi


def test_unadjusted_all_items_series_and_period_order():
    original = json.loads((Path(__file__).parent / "fixtures/bls_cpi_1913.json").read_text())
    frame = build_cpi({API: original}).observations
    assert list(frame.date[[frame.index[0], frame.index[-1]]]) == ["1913-01-01", "1913-12-01"]
    assert frame.value.iloc[0] == 9.8
    original["Results"]["series"][0]["seriesID"] = "CUSR0000SA0"
    with pytest.raises(ValueError, match="incorrect BLS"):
        build_cpi({API: original})
