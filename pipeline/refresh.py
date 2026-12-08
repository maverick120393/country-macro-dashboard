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


def refresh_cpi(snapshot=None):
    """Replay a raw snapshot or obtain a new release. Validate before writing."""
    import gzip
    import json
    from pathlib import Path
    from tempfile import TemporaryDirectory

    from pipeline.sources.mospi import build_cpi, fetch_cpi

    root = Path(__file__).resolve().parents[1] / "data"
    payload = fetch_cpi() if snapshot is None else snapshot
    candidate = build_cpi(payload)
    raw = gzip.compress(json.dumps(payload, separators=(",", ":")).encode(), mtime=0)
    with TemporaryDirectory(dir=root) as stage:
        staged = Path(stage)
        (staged / "cpi.json.gz").write_bytes(raw)
        candidate.observations.to_csv(staged / "cpi.csv", index=False)
        metadata_path = root / "metadata.json"
        metadata = json.loads(metadata_path.read_text()) if metadata_path.exists() else {}
        metadata.update(candidate.metadata)
        (staged / "metadata.json").write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n")
        for name, dest in (("cpi.json.gz", "raw"), ("cpi.csv", "processed"), ("metadata.json", "")):
            (staged / name).replace(root / dest / name)
    return candidate


if __name__ == "__main__":
    refresh_cpi()
