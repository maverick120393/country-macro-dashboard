"""BLS all-items CPI-U for the US city average, unadjusted."""

from datetime import date
import json

import pandas as pd

from pipeline.refresh import fetch_bytes, prepare
from pipeline.validate import COLUMNS

ID = "CUUR0000SA0"
API = f"https://api.bls.gov/publicAPI/v2/timeseries/data/{ID}"


def fetch_cpi():
    end = date.today().year
    payload = {}
    for year in range(2012, end + 1, 10):
        url = f"{API}?startyear={year}&endyear={min(end, year + 9)}"
        payload[url] = json.loads(fetch_bytes(url))
    return payload


def build_cpi(payload):
    rows = []
    for url, response in payload.items():
        if response.get("status") != "REQUEST_SUCCEEDED":
            raise ValueError(f"BLS request failed: {response.get('message')}")
        series = response["Results"]["series"]
        if len(series) != 1 or series[0]["seriesID"] != ID or not series[0]["data"]:
            raise ValueError("Missing or incorrect BLS series")
        for item in series[0]["data"]:
            period = item["period"]
            if period == "M13" or item["value"] == "-":
                continue
            if period not in {f"M{i:02d}" for i in range(1, 13)}:
                raise ValueError(f"Unknown BLS period {period}")
            day = f"{item['year']}-{period[1:]}-01"
            rows.append([day, "us_cpi_u", float(item["value"]), "1982–84=100", "monthly",
                         "Bureau of Labor Statistics", url, "CPI-U, US city average, all items, unadjusted."])
    return prepare(pd.DataFrame(rows, columns=COLUMNS).sort_values("date"))
