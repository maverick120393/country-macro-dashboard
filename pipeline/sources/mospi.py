"""MoSPI all-India Combined CPI. Snapshot keys retain the complete query URL."""

import calendar
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode

import pandas as pd

from pipeline.refresh import fetch_bytes, prepare

API = "https://api.mospi.gov.in/api/cpi/getCPIData"
WEIGHTS = Path(__file__).resolve().parents[2] / "data/reference/cpi_weights.csv"
MONTHS = {month: i for i, month in enumerate(calendar.month_name) if i}
PORTAL = "https://esankhyiki.mospi.gov.in/macroindicators?product=cpi&tab=api"
OLD_GROUPS = {"general-overall": "general", "food and beverages-overall": "food",
              "fuel and light-overall": "household_fuel"}
OLD_ITEMS = {"petrol for vehicle": "petrol", "diesel for vehicle": "diesel"}
NEW_CODES = {"01": "food", "04.5": "household_fuel", "07.2.2": "vehicle_fuel"}


def _pages(query):
    pages = {}
    count = 0
    expected = None
    page = 1
    while True:
        url = API + "?" + urlencode({**query, "limit": 100, "page": page})
        payload = json.loads(fetch_bytes(url))
        if payload.get("statusCode") is not True or not payload.get("data"):
            raise ValueError(f"No usable response for {url}")
        meta = payload["meta_data"]
        if expected is None:
            expected = meta["totalRecords"]
        if meta["page"] != page or meta["totalRecords"] != expected:
            raise ValueError(f"Inconsistent pagination for {url}")
        pages[url] = payload
        count += len(payload["data"])
        if page == meta["totalPages"]:
            break
        page += 1
    if count != expected:
        raise ValueError(f"Incomplete response for {query}")
    return pages


def fetch_cpi():
    old = dict(base_year=2012, level="Group", state_code=99, sector_code=3)
    new = dict(base_year=2024, series="Current", state_code=1, sector_code=3)
    queries = [
        dict(old, series="Back", subgroup_code="0.99"),
        dict(old, series="Current", subgroup_code="0.99,1.99,5.99"),
        dict(base_year=2012, level="Item", series="Current",
             item_code="6.1.03.2.1.01.0,6.1.03.2.1.02.0"),
        dict(new, division_code=0), dict(new, division_code=1),
        dict(new, group_code=11), dict(new, class_code=55),
    ]
    snapshot = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        for pages in pool.map(_pages, queries):
            snapshot.update(pages)
    return snapshot


def parse_cpi(snapshot):
    """Extract only the selected hierarchy nodes, preserving each record's origin."""
    records = []
    for url, payload in snapshot.items():
        if payload.get("statusCode") is not True:
            raise ValueError(f"Publisher error in {url}")
        for row in payload["data"]:
            base = str(row.get("baseyear", row.get("base_year")))
            if base not in ("2012", "2024"):
                raise ValueError(f"Unknown basket {base}")
            if base == "2012" and row.get("item"):
                # The 2012 item endpoint only publishes All-India Combined.
                component = OLD_ITEMS.get(row["item"].casefold())
            else:
                if (row["state"].casefold(), row["sector"].casefold()) != ("all india", "combined"):
                    raise ValueError(f"Unexpected geography in {url}")
                if base == "2012":
                    component = OLD_GROUPS.get(row["subgroup"].casefold())
                elif row["division"] == "CPI (General)" and not row["group"]:
                    component = "general"
                else:
                    component = NEW_CODES.get(row["code"])
            if component and row["index"] is not None:
                records.append({
                    "date": pd.Timestamp(int(row["year"]), MONTHS[row["month"]], 1),
                    "basket": base, "component": component, "index": float(row["index"]),
                    "inflation": row["inflation"], "back": "series=Back" in url, "url": url,
                })
    frame = pd.DataFrame(records)
    key = ["date", "basket", "component", "back"]
    if frame.empty or frame.duplicated(key).any() or not frame["index"].gt(0).all():
        raise ValueError("Missing, duplicate or invalid CPI indices")
    frame["inflation"] = pd.to_numeric(frame["inflation"], errors="raise")
    return frame


def calendar_yoy(values):
    monthly = values.asfreq("MS")
    return monthly.div(monthly.shift(12)).sub(1).mul(100)


def build_cpi(snapshot):
    inputs = parse_cpi(snapshot)
    weights = pd.read_csv(WEIGHTS, dtype={"basket": str})
    output = []
    for base, group in inputs.groupby("basket"):
        # Current levels supersede overlapping back-series levels. For headline
        # rates retain the published back-series rate when Current has none.
        ordered = group.sort_values("back", ascending=False)
        unique = ordered.drop_duplicates(["date", "component"], keep="last")
        levels = unique.pivot(index="date", columns="component", values="index").asfreq("MS")
        general = ordered.loc[ordered.component == "general"]
        general_rows = general.drop_duplicates("date", keep="last").set_index("date")
        published = general.dropna(subset=["inflation"]).drop_duplicates("date", keep="last").set_index("date")
        headline = published["inflation"].combine_first(calendar_yoy(levels["general"]))
        w = weights.loc[weights.basket == base].set_index("component")["value"]
        excluded = levels[w.index].mul(w).sum(axis=1, min_count=len(w))
        retained = (100 * levels["general"] - excluded) / (100 - w.sum())
        core = calendar_yoy(retained)
        for series, observations in (("cpi_headline_yoy", headline), ("cpi_core_yoy", core)):
            for date, value in observations.dropna().sort_index().items():
                if (date < pd.Timestamp("2026-01-01")) != (base == "2012"):
                    continue
                first = "2015-01-01" if series == "cpi_core_yoy" else "2012-01-01"
                if date < pd.Timestamp(first):
                    continue
                url = general_rows.loc[date, "url"]
                note = f"All-India Combined, {base}=100. "
                if series == "cpi_core_yoy":
                    note += "Same-basket YoY after removing weighted food, household and transport fuels."
                elif date in published.index:
                    url = published.loc[date, "url"]
                    note += "Published headline YoY."
                else:
                    note += "YoY from the published indices for the same calendar month."
                output.append([date.strftime("%Y-%m-%d"), series, value, "% YoY", "monthly",
                               "MoSPI / NSO", url, note])
    from pipeline.validate import COLUMNS
    candidate = prepare(pd.DataFrame(output, columns=COLUMNS).sort_values(["series", "date"]))
    for name, first in (("cpi_headline_yoy", "2012-01-01"), ("cpi_core_yoy", "2015-01-01")):
        if candidate.metadata.get(name, {}).get("first_obs") != first:
            raise ValueError(f"Incomplete history for {name}")
        if candidate.metadata[name]["latest_obs"] < "2026-01-01":
            raise ValueError(f"Missing new-basket history for {name}")
    return candidate
