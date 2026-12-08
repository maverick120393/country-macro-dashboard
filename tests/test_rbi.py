import gzip
import json
from pathlib import Path

import pytest

from pipeline.sources.rbi import build_repo, handbook_rates, resolution_rate


def test_handbook_reads_repo_column_and_skips_other_policy_changes():
    source = (Path(__file__).parent / "fixtures/rbi_policy_table.html").read_text()
    assert handbook_rates(source) == {"2011-10-25": 8.5, "2012-04-17": 8.0}
    with pytest.raises(ValueError, match="header"):
        handbook_rates(source.replace("Reverse Repo", "Unknown"))


def test_archived_resolutions_and_handbook():
    file = Path(__file__).resolve().parents[1] / "data/raw/repo.json.gz"
    docs = json.loads(gzip.decompress(file.read_bytes()))
    frame = build_repo(docs).observations.set_index("date")
    assert frame.value["2026-10-07"] == 5.5
    assert frame.value["2026-12-04"] == 6.0
    assert frame.value["2008-06-12"] == 8.0


def test_resolution_rejects_unrelated_html():
    with pytest.raises(ValueError):
        resolution_rate("<p>Archive unavailable.</p>")
