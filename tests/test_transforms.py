import pandas as pd
import pytest

from pipeline.transforms import linked_india_cpi, real_exchange_index


def test_link_only_earlier_all_items_levels():
    inputs = pd.DataFrame([
        ("2024-12-01", "2012", 190.), ("2025-01-01", "2012", 193.),
        ("2025-01-01", "2024", 102.)], columns=["date", "basket", "index"])
    inputs["date"] = pd.to_datetime(inputs.date)
    linked = linked_india_cpi(inputs.assign(back=False, component="general"), .5267)
    assert linked.tolist() == pytest.approx([190 * .5267, 102.])


def test_rupee_depreciation_lowers_rer_and_full_sample_rebases_to_100():
    india, us, fx = pd.Series([100., 100.]), pd.Series([110., 110.]), pd.Series([50., 100.])
    index = real_exchange_index(india, us, fx)
    assert index.iloc[1] == pytest.approx(index.iloc[0] / 2)
    assert index.mean() == pytest.approx(100.)
    assert list(index) == pytest.approx([133.3333333, 66.6666667])
