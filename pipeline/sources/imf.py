"""IMF WEO fiscal series with vintage-specific country metadata."""

import csv
from hashlib import sha256
from io import BytesIO, StringIO
import re
from urllib.error import HTTPError
from urllib.parse import urljoin
from urllib.request import Request, urlopen
from xml.etree import ElementTree
from zipfile import ZipFile

import pandas as pd

from pipeline.refresh import fetch_bytes, prepare
from pipeline.validate import COLUMNS

PAGE = "https://data.imf.org/en/datasets/IMF.RES:WEO"
API = "https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.RES/WEO/+/IND.GGXWDG_NGDP+GGXCNL_NGDP.A"
SERIES = {"GGXWDG_NGDP": "govt_debt", "GGXCNL_NGDP": "fiscal_balance"}


def workbook_metadata(blob):
    with ZipFile(BytesIO(blob)) as book:
        strings = ["".join(s.itertext()) for s in ElementTree.fromstring(book.read("xl/sharedStrings.xml"))]
        wb = ElementTree.fromstring(book.read("xl/workbook.xml"))
        sheet = next(s for s in wb.findall(".//{*}sheet") if s.get("name") == "Countries")
        rel = next(v for k, v in sheet.attrib.items() if k.endswith("}id"))
        relations = ElementTree.fromstring(book.read("xl/_rels/workbook.xml.rels"))
        target = next(r.get("Target") for r in relations if r.get("Id") == rel)
        found = {}
        header = {}
        with book.open("xl/" + target) as file:
            for _, row in ElementTree.iterparse(file, events=("end",)):
                if not row.tag.endswith("}row"):
                    continue
                cells = {}
                for c in row.findall("{*}c"):
                    v = c.findtext("{*}v")
                    if v is not None:
                        cells[c.get("r").rstrip("0123456789")] = strings[int(v)] if c.get("t") == "s" else v
                if not header:
                    header = cells
                else:
                    values = {header[k]: v for k, v in cells.items() if k in header}
                    key = values.get("INDICATOR.ID")
                    if values.get("COUNTRY.ID") == "IND" and key in SERIES:
                        found[key] = values
                row.clear()
                if set(found) == SERIES.keys():
                    break
    if set(found) != SERIES.keys():
        raise ValueError("Both India fiscal metadata records are required")
    return found


def fetch_weo():
    try:
        page = fetch_bytes(PAGE).decode()
    except HTTPError as exc:
        if exc.code != 403:
            raise
        # Some public clients can access the IMF download but not its landing page.
        page = ""
    link = re.search(r'href="([^"]+/WEO(?:Apr|Oct)\d{4}all\.xlsx)"', page, re.I)
    url = urljoin(PAGE, link[1]) if link else (
        "https://data.imf.org/-/media/iData/External-Storage/Documents/"
        "0FA3DC49A04D446E9D69DBEB29979E1C/en/WEOOct2026all.xlsx"
    )
    with urlopen(url, timeout=60) as response:
        blob = response.read()
    with urlopen(Request(API, headers={"Accept": "text/csv"}), timeout=60) as response:
        data = response.read().decode("utf-8-sig")
    return {"api_url": API, "csv": data, "metadata_url": url, "sha256": sha256(blob).hexdigest(),
            "metadata": workbook_metadata(blob)}


def build_weo(payload):
    rows = []
    for obs in csv.DictReader(StringIO(payload["csv"])):
        key, year = obs["INDICATOR"], int(obs["TIME_PERIOD"])
        if key not in SERIES or (obs["COUNTRY"], obs["FREQUENCY"], obs["SCALE"]) != ("IND", "A", "0"):
            raise ValueError("Unexpected WEO series identity or scale")
        meta = payload["metadata"][key]
        if meta["START_END_MONTHS_OF_REPORTING_YEAR"] != "April/March":
            raise ValueError("Unexpected WEO fiscal calendar")
        actual = re.fullmatch(r"FY(\d{4})/\d{2}", meta["LATEST_ACTUAL_ANNUAL_DATA"])
        if not actual:
            raise ValueError("Missing series-specific actual boundary")
        value = float(obs["OBS_VALUE"])
        if abs(value - float(meta[str(year)])) > 0.00051:
            raise ValueError(f"WEO workbook and API vintages differ for {key} {year}")
        status = "actual" if year <= int(actual[1]) else "estimate/projection"
        rows.append([f"{year}-04-01", SERIES[key], value, "% of GDP", "annual", "IMF WEO",
                     payload["api_url"], f"General government, April–March FY, {key}.", status,
                     f"FY{year}-{(year + 1) % 100:02d}"])
    result = prepare(pd.DataFrame(rows, columns=[*COLUMNS, "status", "fiscal_year"]).sort_values(["series", "date"]))
    if result.metadata.keys() != set(SERIES.values()):
        raise ValueError("Incomplete WEO fiscal series")
    for key, name in SERIES.items():
        result.metadata[name].update(latest_actual_fy=payload["metadata"][key]["LATEST_ACTUAL_ANNUAL_DATA"],
                                     vintage_url=payload["metadata_url"])
    return result
