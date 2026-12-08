import pandas as pd
import pytest

from pipeline.refresh import prepare
from pipeline.validate import COLUMNS


def example():
    return pd.DataFrame([
        ["2014-01-01", "test_index", 100, "index", "monthly", "Test fixture",
         "https://example.org/test", "Parser contract test"],
    ], columns=COLUMNS)


def test_candidate_metadata():
    assert prepare(example()).metadata["test_index"]["first_obs"] == "2014-01-01"


@pytest.mark.parametrize("problem", ["duplicate", "order", "date", "missing", "infinite"])
def test_invalid_candidates(problem):
    frame = example()
    if problem in ("order", "duplicate"):
        prior = frame.assign(date="2013-12-01") if problem == "order" else frame
        frame = pd.concat([frame, prior], ignore_index=True)
    elif problem == "date":
        frame.loc[0, "date"] = "2014-02-30"
    elif problem == "missing":
        frame = frame.drop(columns="source")
    else:
        frame = frame.assign(value=float("inf"))
    with pytest.raises(ValueError):
        prepare(frame)
