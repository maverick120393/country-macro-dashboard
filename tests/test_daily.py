from hashlib import sha256
import json
from shutil import copytree
from urllib.error import URLError

import pytest

from pipeline.daily import DATA, read_raw, refresh_release


def test_partial_retains_source_and_marks_dependents(tmp_path):
    root = copytree(DATA, tmp_path / "release")
    before = (root / "processed/fx.csv").read_bytes()

    def acquire(name, directory):
        if name == "fx":
            raise URLError("Publisher unavailable")
        return read_raw(directory, name)

    run = refresh_release(root, acquire, "partial-test")
    assert run["status"] == "partial"
    assert (root / "processed/fx.csv").read_bytes() == before
    metadata = json.loads((root / "metadata.json").read_text())
    for key in ("inr_per_usd", "rer", "oil_inr"):
        assert metadata[key]["retained_error"]
        assert run["series"][key]["retry_pending"]
        assert run["series"][key]["stale"] == metadata[key]["validation"]["stale"]
        assert run["series"][key]["status"] == "retained"


def test_invalid_response_never_publishes_candidate(tmp_path):
    root = copytree(DATA, tmp_path / "release")
    paths = [*root.glob("processed/*"), *root.glob("raw/*"), root / "metadata.json"]
    hashes = {p: sha256(p.read_bytes()).digest() for p in paths}
    def acquire(name, directory):
        if name == "gdp":
            raise ValueError("GDP schema changed")
        return read_raw(directory, name)
    with pytest.raises(ValueError, match="GDP schema changed"):
        refresh_release(root, acquire)
    assert all(sha256(p.read_bytes()).digest() == h for p,h in hashes.items())
    assert json.loads((root / "refresh_log.jsonl").read_text().splitlines()[-1])["status"] == "failed"
