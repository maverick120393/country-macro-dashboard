import json
from pathlib import Path

import pytest

from pipeline.sources.imf import build_weo


def test_weo_labels_and_actual_boundary_use_series_metadata():
    source = json.loads((Path(__file__).parent / "fixtures/imf_india_fiscal.json").read_text())
    frame = build_weo(source).observations
    assert set(frame.loc[frame.status == "actual", "fiscal_year"]) == {"FY2024-25"}
    assert set(frame.loc[frame.status == "estimate/projection", "fiscal_year"]) == {"FY2025-26"}
    source["metadata"]["GGXWDG_NGDP"]["2024"] = "81"
    with pytest.raises(ValueError, match="vintages"):
        build_weo(source)
