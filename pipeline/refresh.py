"""Acquire publisher responses and validate candidate releases before publication."""

from dataclasses import dataclass
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import pandas as pd

from pipeline.validate import validate


def fetch_bytes(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": "IndiaMacroMonitor/1.0 (FINC-470)"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=60) as response:
                return response.read()
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
            delay = exc.headers.get("Retry-After", "")
            sleep(int(delay) if delay.isdecimal() else 2 ** attempt)
        except (TimeoutError, URLError):
            if attempt == 2:
                raise
            sleep(2 ** attempt)
    raise RuntimeError("Publisher request exhausted retries")


@dataclass
class Candidate:
    observations: pd.DataFrame
    metadata: dict


def prepare(frame: pd.DataFrame) -> Candidate:
    validate(frame)
    result = {}
    for series, rows in frame.groupby("series", sort=True):
        result[series] = {
            "rows": len(rows),
            "first_obs": rows["date"].iloc[0],
            "latest_obs": rows["date"].iloc[-1],
            "source_url": rows["source_url"].iloc[-1],
            "units": rows["units"].iloc[-1],
            "frequency": rows["frequency"].iloc[-1],
        }
    return Candidate(frame, result)


def publish_dataset(name, payload, candidate):
    """Stage a validated dataset and retain each publisher response for replay."""
    import gzip
    import json
    from pathlib import Path
    from tempfile import TemporaryDirectory


    root = Path(__file__).resolve().parents[1] / "data"
    raw = gzip.compress(json.dumps(payload, separators=(",", ":")).encode(), mtime=0)
    with TemporaryDirectory(dir=root) as stage:
        staged = Path(stage)
        (staged / f"{name}.json.gz").write_bytes(raw)
        candidate.observations.to_csv(staged / f"{name}.csv", index=False)
        metadata_path = root / "metadata.json"
        metadata = json.loads(metadata_path.read_text()) if metadata_path.exists() else {}
        metadata.update(candidate.metadata)
        (staged / "metadata.json").write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n")
        for filename, dest in ((f"{name}.json.gz", "raw"), (f"{name}.csv", "processed"), ("metadata.json", "")):
            (staged / filename).replace(root / dest / filename)
    return candidate


def refresh_cpi(snapshot=None):
    from pipeline.sources.mospi import build_cpi, fetch_cpi

    payload = fetch_cpi() if snapshot is None else snapshot
    return publish_dataset("cpi", payload, build_cpi(payload))


def refresh_repo():
    import gzip
    import json
    from pathlib import Path

    from pipeline.sources.rbi import build_repo, fetch_repo

    raw = Path(__file__).resolve().parents[1] / "data/raw/repo.json.gz"
    prior = json.loads(gzip.decompress(raw.read_bytes())) if raw.exists() else {}
    payload = fetch_repo(prior)
    return publish_dataset("repo", payload, build_repo(payload))


def refresh_yield():
    from pipeline.sources.rbi import build_yield, fetch_yield

    payload = fetch_yield()
    return publish_dataset("india_10y", payload, build_yield(payload))


def _refresh_archived(name, fetch, build):
    import gzip
    import json
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / f"data/raw/{name}.json.gz"
    prior = json.loads(gzip.decompress(path.read_bytes())) if path.exists() else {}
    payload = fetch(prior)
    return publish_dataset(name, payload, build(payload))


def refresh_trade():
    from pipeline.sources.commerce import build_trade, fetch_trade
    return _refresh_archived("trade", fetch_trade, build_trade)


def refresh_oil():
    from pipeline.sources.ppac import build_oil, fetch_oil
    return _refresh_archived("oil", fetch_oil, build_oil)


def refresh_fx():
    from pipeline.sources.rbi import build_fx, fetch_fx
    payload = fetch_fx()
    return publish_dataset("fx", payload, build_fx(payload))


def refresh_us_cpi():
    from pipeline.sources.bls import fetch_cpi, build_cpi
    payload = fetch_cpi()
    return publish_dataset("us_cpi", payload, build_cpi(payload))


def refresh_treasury():
    from pipeline.sources.ustreasury import fetch_treasury, build_treasury
    payload = fetch_treasury()
    return publish_dataset("treasury", payload, build_treasury(payload))


def refresh_weo():
    from pipeline.sources.imf import fetch_weo, build_weo
    payload = fetch_weo()
    return publish_dataset("weo", payload, build_weo(payload))


def refresh_gdp():
    from pipeline.sources.mospi import fetch_gdp, build_gdp
    payload = fetch_gdp()
    return publish_dataset("gdp", payload, build_gdp(payload))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("source", choices=["cpi", "repo", "india_10y", "trade", "oil", "fx", "us_cpi", "treasury", "weo", "gdp"])
    source = parser.parse_args().source
    {"cpi": refresh_cpi, "repo": refresh_repo, "india_10y": refresh_yield, "trade": refresh_trade, "oil": refresh_oil, "fx": refresh_fx, "us_cpi": refresh_us_cpi, "treasury": refresh_treasury, "weo": refresh_weo, "gdp": refresh_gdp}[source]()
