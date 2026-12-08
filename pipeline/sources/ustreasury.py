"""US Treasury daily nominal par yields sampled at month-end."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from xml.etree import ElementTree

import pandas as pd

from pipeline.refresh import fetch_bytes, prepare
from pipeline.transforms import monthly_treasury
from pipeline.validate import COLUMNS

API = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value="


def fetch_treasury():
    urls = [API + str(year) for year in range(2012, date.today().year + 1)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        return {url: body.decode() for url, body in zip(urls, pool.map(fetch_bytes, urls))}


def parse_treasury(document):
    root = ElementTree.fromstring(document)
    if root.tag.split("}")[-1] != "feed" or root.find("{*}title") is None:
        raise ValueError("Unexpected Treasury XML feed")
    records = []
    for row in root.findall(".//{*}properties"):
        day = row.findtext("{*}NEW_DATE")
        rate = row.findtext("{*}BC_10YEAR")
        if day and rate:
            records.append({"date": day[:10], "value": float(rate)})
    if not records:
        raise ValueError("Missing nominal ten-year par yields")
    return pd.DataFrame(records)


def build_treasury(payload, as_of=None):
    daily = pd.concat([parse_treasury(doc).assign(source_url=url) for url, doc in payload.items()])
    if daily.date.duplicated().any():
        raise ValueError("Duplicate Treasury trading date")
    months = monthly_treasury(daily, as_of or date.today())
    rows = [[month.date().isoformat(), "us_10y", row.value, "% per annum", "monthly", "US Treasury",
             row.source_url, "Last observed daily nominal par yield within the calendar month.",
             row.observed_on.date().isoformat()] for month, row in months.iterrows()]
    return prepare(pd.DataFrame(rows, columns=[*COLUMNS, "observed_on"]))
