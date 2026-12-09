"""Stage an entire release before making it available for one Git publication."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
from os import environ
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
from urllib.error import URLError
from http.client import HTTPException
from uuid import uuid4

import pandas as pd
from playwright.sync_api import TimeoutError as BrowserTimeout

from dashboard.readings import snapshot
from pipeline.refresh import DATA, read_raw, publish_dataset, refresh_derived
from pipeline.sources import bls, commerce, imf, mospi, ppac, rbi, ustreasury
from pipeline.validate import audit_release, is_overdue

# Each source returns its own publisher's responses. Revisions replace the matching vintage.
ADAPTERS = {
    "cpi": (mospi.fetch_cpi, mospi.build_cpi), "repo": (rbi.fetch_repo, rbi.build_repo),
    "india_10y": (rbi.fetch_yield, rbi.build_yield), "trade": (commerce.fetch_trade, commerce.build_trade),
    "oil": (ppac.fetch_oil, ppac.build_oil), "fx": (rbi.fetch_fx, rbi.build_fx),
    "us_cpi": (bls.fetch_cpi, bls.build_cpi), "treasury": (ustreasury.fetch_treasury, ustreasury.build_treasury),
    "weo": (imf.fetch_weo, imf.build_weo), "gdp": (mospi.fetch_gdp, mospi.build_gdp),
}
DEPENDENCIES = {
    "india_cpi_linked": {"cpi"}, "rer": {"cpi", "us_cpi", "fx"}, "oil_inr": {"oil", "fx"},
    "yield_spread": {"india_10y", "treasury"}, "yield_ratio": {"india_10y", "treasury"},
    "repo_month_end": {"repo"}, "real_policy": {"repo", "cpi"},
}


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fetch(name, directory):
    fetcher = ADAPTERS[name][0]
    if name in {"repo", "trade", "oil"}:
        return fetcher(read_raw(directory, name))
    return fetcher()


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def append_log(path, record):
    with path.open("a", encoding="utf-8") as log:
        log.write(json.dumps(record, sort_keys=True) + "\n")


def refresh_release(directory=DATA, acquire=fetch, run_id=None):
    started = utc()
    run_id = run_id or str(uuid4())
    meta_path = directory / "metadata.json"
    previous = json.loads(meta_path.read_text())
    results = {k: dict(status="unchanged", rows=m["rows"], latest_obs=m["latest_obs"], changed=False,
                       source_url=m["source_url"], fallback_used=False, error=None) for k, m in previous.items()}
    record = dict(run_id=run_id, started_at_utc=started, series=results)
    failed = {}
    active = []
    try:
        with TemporaryDirectory(dir=directory.parent) as temporary:
            stage = Path(temporary) / "data"
            copytree(directory, stage)
            with ThreadPoolExecutor(max_workers=4) as pool:
                jobs = {pool.submit(acquire, name, directory): name for name in ADAPTERS}
                for future in as_completed(jobs):
                    name = jobs[future]
                    previous_rows = pd.read_csv(directory / "processed" / f"{name}.csv")
                    active = list(previous_rows.series.unique())
                    try:
                        payload = future.result()
                    except (URLError, TimeoutError, ConnectionError, HTTPException, BrowserTimeout) as exc:
                        failed[name] = f"{type(exc).__name__}: {str(exc).splitlines()[0][:300]}"
                        for key in active:
                            results[key].update(status="retained", error=failed[name])
                            if hasattr(exc, "dbie_timeouts"):
                                results[key]["dbie_timeouts"] = exc.dbie_timeouts
                        print(f"{name}: retained previous release ({failed[name]})", flush=True)
                        continue
                    if name == "india_10y":
                        results["india_10y"]["dbie_timeouts"] = payload.get("dbie_timeouts", 0)
                    candidate = ADAPTERS[name][1](payload)
                    if set(candidate.metadata) != set(active):
                        raise ValueError(f"{name}: source series identity changed")
                    for key, item in candidate.metadata.items():
                        if item["latest_obs"] < previous[key]["latest_obs"]:
                            raise ValueError(f"{key}: publisher coverage regressed")
                    publish_dataset(name, payload, candidate, stage)
                    print(f"{name}: validated", flush=True)
            active = list(DEPENDENCIES)
            if len(failed) == len(ADAPTERS):
                raise RuntimeError("All publishers unavailable")
            refresh_derived(stage, as_of=started[:10])
            meta = json.loads((stage / "metadata.json").read_text())
            for name in [*ADAPTERS, "derived"]:
                before = pd.read_csv(directory / "processed" / f"{name}.csv", dtype=str)
                after = pd.read_csv(stage / "processed" / f"{name}.csv", dtype=str)
                for key, rows in after.groupby("series"):
                    active = [key]
                    prior = before.loc[before.series.eq(key)].reset_index(drop=True)
                    changed = not rows.reset_index(drop=True).equals(prior)
                    deps = sorted(DEPENDENCIES.get(key, set()) & failed.keys())
                    error = failed.get(name) or (f"Retained inputs: {', '.join(deps)}" if deps else None)
                    if error:
                        meta[key]["retained_error"] = error
                    else:
                        meta[key].pop("retained_error", None)
                    results[key].update(status="retained" if error else ("updated" if changed else "unchanged"),
                                        changed=changed, error=error, rows=len(rows), latest_obs=meta[key]["latest_obs"],
                                        source_url=meta[key]["source_url"])
            write_json(stage / "metadata.json", meta)
            audited = audit_release(stage, started[:10])
            for key, item in results.items():
                item["stale"] = audited[key]["validation"]["stale"]
                item["retry_pending"] = bool(audited[key].get("retained_error"))
            write_json(stage / "metadata.json", audited)
            (stage / "processed/readings.json").write_text(snapshot(stage / "processed"))
            from verify.verify_sources import checked_rows
            checked_rows(stage)
            record.update(status="partial" if failed else "success", finished_at_utc=utc())
            append_log(stage / "refresh_log.jsonl", record)
            # The Actions checkout is isolated. The remote publication boundary is the Git commit.
            for folder in ("raw", "processed"):
                for path in (stage / folder).iterdir():
                    path.replace(directory / folder / path.name)
            for file in ("metadata.json", "refresh_log.jsonl"):
                (stage / file).replace(directory / file)
    except Exception as exc:
        # No candidate from a failed validation is committed. Log the retained coordinates.
        for key, item in results.items():
            item.update(status="failed" if key in active else "retained", changed=False,
                        rows=previous[key]["rows"], latest_obs=previous[key]["latest_obs"], source_url=previous[key]["source_url"])
            old = previous[key]
            item["stale"] = is_overdue(old["frequency"], old["validation"]["freshness_anchor"], started)
            item["retry_pending"] = key in active or bool(old.get("retained_error")) or bool(item["error"])
            if key in active:
                item["error"] = str(exc)[:400]
        record.update(status="failed", finished_at_utc=utc(), error=str(exc)[:400])
        append_log(directory / "refresh_log.jsonl", record)
        raise
    return record


if __name__ == "__main__":
    run = environ.get("GITHUB_RUN_ID")
    result = refresh_release(run_id=f"{run}-{environ['GITHUB_RUN_ATTEMPT']}" if run else None)
    print(f"Release {result['run_id']}: {result['status']}")
