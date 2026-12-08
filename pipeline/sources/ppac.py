"""Monthly Indian-basket FOB prices from PPAC's historical workbook and public price table."""

import calendar
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree
from zipfile import ZipFile

import pandas as pd

from pipeline.refresh import fetch_bytes, prepare
from pipeline.validate import COLUMNS

PAGE = "https://ppac.gov.in/prices/international-prices-of-crude-oil"
API = "https://ppac.gov.in/AjaxController/getInternationalPricesCrudeOil"
WORKBOOK = Path(__file__).resolve().parents[2] / "data/raw/ppac_historical.xlsx"
DIGEST = "116f875046314fe2f7b4a83fa3b9731bc09613463c9e8c35915fb415e2a1aa8d"
MIX_NOTE = "In March 2026 the Indian basket changed from 78.71% sour and 21.29% sweet crude to 38.98% sour and 61.02% sweet crude."


def parse_history(path):
    if sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Historical PPAC workbook hash differs from the verified download")
    with ZipFile(path) as archive:
        strings = ["".join(cell.itertext()) for cell in ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))]
        sheet = ElementTree.fromstring(archive.read("xl/worksheets/sheet1.xml"))
    prices, ratios = {}, {}
    for row in sheet.findall(".//{*}row"):
        cells = {}
        for cell in row.findall("{*}c"):
            value = cell.findtext("{*}v")
            if value is not None:
                column = cell.attrib["r"].rstrip("0123456789")
                cells[column] = strings[int(value)] if cell.get("t") == "s" else value
        fy = cells.get("A", "")
        if re.fullmatch(r"\d{4}-\d{2}", fy):
            ratios[fy] = cells["O"]
            april = pd.Period(f"{fy[:4]}-04", freq="M")
            for offset, column in enumerate("BCDEFGHIJKLM"):
                prices[april + offset] = float(cells[column])
    if list(prices) != list(pd.period_range("2000-04", "2026-03", freq="M")):
        raise ValueError("Incomplete historical PPAC workbook")
    return prices, ratios


def fetch_oil(prior=None):
    payload = dict(prior or {})
    page = fetch_bytes(PAGE).decode()
    selector = re.search(r'<select[^>]+id="financialYear"[^>]*>(.*?)</select>', page, re.S)
    years = re.findall(r'<option value="(\d{4}-\d{4})"', selector[1]) if selector else []
    if not years:
        raise ValueError("No public PPAC reporting year")
    for year in years:
        params = urlencode({"financialYear": year, "reportBy": 4, "pageId": 30}).encode()
        with urlopen(Request(API, data=params, headers={"Referer": PAGE}), timeout=45) as response:
            table = json.load(response)["result"]
        if not table:
            raise ValueError(f"No PPAC report for {year}")
        payload[year] = table
    return payload


def build_oil(payload, as_of=None):
    prices, ratios = parse_history(WORKBOOK)
    sources = dict.fromkeys(prices, PAGE)
    cutoff = pd.Period(as_of or date.today(), freq="M")
    notes = {}
    for year, table in sorted(payload.items()):
        april = pd.Period(f"{year[:4]}-04", freq="M")
        records = list(table.values()) if isinstance(table, dict) else table
        fy = year[:5] + year[-2:]
        rows = [r for r in records if r["title"].strip() == fy]
        if len(rows) != 1:
            raise ValueError(f"Expected one PPAC fiscal-year row for {fy}")
        row = rows[0]
        notes[fy] = [r["title"].strip() for r in records if "ratio" in r["title"].lower()]
        reported = pd.to_datetime(row["modified_date"], format="%d-%m-%Y")
        for offset in range(12):
            period = april + offset
            value = row[calendar.month_name[period.month].lower()]
            if value in ("", None):
                continue
            # A number in the publisher's in-progress month is a month-to-date average.
            if period >= cutoff or reported.date() < period.end_time.date():
                continue
            if period in prices:
                raise ValueError(f"Duplicate PPAC month {period}")
            prices[period] = float(value)
            sources[period] = row["file_name"]
    if max(prices) < pd.Period("2026-04", freq="M") or sorted(prices) != list(
            pd.period_range(min(prices), max(prices), freq="M")):
        raise ValueError("Gap in PPAC historical and current monthly coverage")
    rows = [[p.start_time.date().isoformat(), "indian_basket_usd", prices[p], "USD/barrel", "monthly",
             "Petroleum Planning & Analysis Cell", sources[p], "PPAC calendar-month average of daily FOB prices."]
            for p in sorted(prices)]
    candidate = prepare(pd.DataFrame(rows, columns=COLUMNS))
    candidate.metadata["indian_basket_usd"].update(workbook_sha256=DIGEST, workbook_accessed="2026-12-08",
        historical_fy_sour_sweet=ratios, current_composition_notes=notes)
    return candidate
