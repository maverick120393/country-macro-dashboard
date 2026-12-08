"""Acquire publisher responses and validate candidate releases before publication."""

from dataclasses import dataclass
from pathlib import Path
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


DATA = Path(__file__).resolve().parents[1] / "data"


def read_raw(directory, name):
    import json
    import gzip

    with gzip.open(directory / "raw" / f"{name}.json.gz", "rt", encoding="utf-8") as raw:
        return json.load(raw)


def publish_dataset(name, payload, candidate, root=DATA):
    """Stage a validated dataset and retain each publisher response for replay."""
    import gzip
    import json
    from pathlib import Path
    from tempfile import TemporaryDirectory


    raw = gzip.compress(json.dumps(payload, separators=(",", ":")).encode(), mtime=0)
    with TemporaryDirectory(dir=root) as stage:
        staged = Path(stage)
        (staged / f"{name}.json.gz").write_bytes(raw)
        candidate.observations.to_csv(staged / f"{name}.csv", index=False)
        metadata_path = root / "metadata.json"
        metadata = json.loads(metadata_path.read_text()) if metadata_path.exists() else {}
        published = pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds")
        for record in candidate.metadata.values():
            record["published_at_utc"] = published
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


def refresh_derived(root=DATA, as_of=None):
    import gzip
    import json
    from hashlib import sha256
    from pathlib import Path
    from pipeline.sources.mospi import parse_cpi, PORTAL
    from pipeline.sources.ppac import PAGE
    from pipeline.sources.bls import API as BLS
    from pipeline.transforms import inr_oil_price, linked_india_cpi, monthly_policy, real_exchange_index, yield_comparison
    from pipeline.validate import COLUMNS

    files = {name: root / "processed" / f"{name}.csv" for name in
             ("india_10y", "treasury", "fx", "us_cpi", "oil", "repo", "cpi")}
    inputs = {name: pd.read_csv(path) for name, path in files.items()}
    raw_cpi = root / "raw/cpi.json.gz"
    link = root / "reference/cpi_link.csv"
    factor = pd.read_csv(link).value.item()
    india = linked_india_cpi(parse_cpi(json.loads(gzip.decompress(raw_cpi.read_bytes()))), factor)
    def indexed(name):
        frame = inputs[name]
        return frame.set_index(pd.to_datetime(frame.date)).value
    fx = inputs["fx"]
    rer = real_exchange_index(india, indexed("us_cpi"), indexed("fx"))
    prices = inr_oil_price(inputs["oil"], fx)
    yields = yield_comparison(inputs["india_10y"], inputs["treasury"])
    repo, cpi = inputs["repo"], inputs["cpi"]
    policy = monthly_policy(repo, cpi, as_of or max(repo.date.max(), cpi.date.max()))
    rows = []
    def add(series, values, unit, source, url, note):
        for d, v in values.dropna().items():
            rows.append([pd.Timestamp(d).date().isoformat(), series, v, unit, "monthly", source, url, note])
    add("india_cpi_linked", india.loc["2012":], "2024=100", "MoSPI / NSO", PORTAL,
        "Old general index multiplied by the official Combined linking factor, then actual new-basket levels.")
    add("rer", rer, "sample mean=100", "MoSPI, BLS and RBI", fx.source_url.iloc[-1],
        f"Invert ₹ per US dollar, multiply by linked India CPI / US CPI, rebase common sample mean to 100. {PORTAL} · {BLS}")
    add("oil_inr", prices, "₹/barrel", "PPAC and RBI", PAGE,
        f"Monthly USD/barrel × monthly-average ₹ per US dollar. {fx.source_url.iloc[-1]}")
    for name, unit, note in (("spread", "percentage points", "India minus US"),
                             ("ratio", "ratio", "(1 + India/100) / (1 + US/100)")):
        add("yield_" + name, yields[name], unit, "RBI and US Treasury", inputs["india_10y"].source_url.iloc[-1],
            f"{note}, using month-end nominal yields. {inputs['treasury'].source_url.iloc[-1]}")
    add("repo_month_end", policy.repo, "% per annum", "Reserve Bank of India", repo.source_url.iloc[-1],
        "Repo rate in effect at the end of each completed month.")
    add("real_policy", policy.real_policy, "percentage points", "RBI and MoSPI", repo.source_url.iloc[-1],
        f"Month-end repo less the same month's headline CPI YoY. {PORTAL}")
    manifest = {str(path.relative_to(root)): sha256(path.read_bytes()).hexdigest()
                for path in [*files.values(), raw_cpi, link]}
    return publish_dataset("derived", manifest, prepare(pd.DataFrame(rows, columns=COLUMNS)), root)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("source", choices=["cpi", "repo", "india_10y", "trade", "oil", "fx", "us_cpi", "treasury", "weo", "gdp", "derived"])
    source = parser.parse_args().source
    {"cpi": refresh_cpi, "repo": refresh_repo, "india_10y": refresh_yield, "trade": refresh_trade, "oil": refresh_oil, "fx": refresh_fx, "us_cpi": refresh_us_cpi, "treasury": refresh_treasury, "weo": refresh_weo, "gdp": refresh_gdp, "derived": refresh_derived}[source]()
