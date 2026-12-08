from shutil import copytree

import pandas as pd
import pytest

from pipeline.refresh import DATA
from verify.verify_sources import checked_rows


def test_source_check_detects_corrupted_derived_value(tmp_path):
    root = copytree(DATA, tmp_path / "data")
    path = root / "processed/derived.csv"
    frame = pd.read_csv(path)
    index = frame.loc[frame.series.eq("rer")].index[-1]
    frame.loc[index, "value"] += .5
    frame.to_csv(path, index=False)
    with pytest.raises(ValueError, match="Source verification failures.*rer"):
        checked_rows(root)
