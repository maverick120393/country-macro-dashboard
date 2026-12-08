import gzip
import json
from pathlib import Path

import pytest

from pipeline.sources.mospi import build_gdp, fiscal_quarter

ARCHIVE = Path(__file__).resolve().parents[1] / "data/raw/gdp.json.gz"


def test_two_base_splice_and_quarter_labels_from_source_fixture():
    data = build_gdp(json.loads(gzip.decompress(ARCHIVE.read_bytes())))
    rows = data.observations.set_index("date")
    assert rows.iloc[0].fiscal_quarter == "Q1 FY2012-13"
    assert fiscal_quarter("2023-03-31") == "Q4 FY2022-23"
    assert data.metadata["gdp_yoy"]["break_date"] == "2023-04-01"
    assert rows.loc["2023-01-01", "base_year"] == "2011-12"
    assert rows.loc["2023-01-01", "value"] == pytest.approx(6.9, abs=.05)
    assert rows.loc["2023-04-01", "value"] == pytest.approx(100 * (6568527 / 6162846 - 1))
    assert rows.loc["2026-07-01", "value"] == pytest.approx(7.9, abs=.05)
