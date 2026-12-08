"""Department of Commerce merchandise trade in current US dollars."""

import calendar
from concurrent.futures import ThreadPoolExecutor
from http.cookiejar import CookieJar
import re
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor, Request

import pandas as pd

from pipeline.refresh import fetch_bytes, prepare
from pipeline.sources.rbi import TableRows
from pipeline.validate import COLUMNS

PORTAL = "https://tradestat.commerce.gov.in/ftpa/"
FLOWS = ("export", "import")


def url_for(flow):
    return f"{PORTAL}{flow}_commodity_group_new"


def fetch_report(job):
    flow, month = job
    url = url_for(flow)
    for attempt in range(3):
        try:
            client = build_opener(HTTPCookieProcessor(CookieJar()))
            with client.open(url, timeout=45) as response:
                form = response.read().decode()
            token = re.search(r'name="_token" value="([^"]+)"', form)
            if not token:
                raise ValueError("Missing Commerce report form")
            prefix = "I" if flow == "import" else ""
            fields = dict(ReportType=1, Month=month.month, Year=month.year, Report=2)
            params = {prefix + key: val for key, val in fields.items()}
            params["_token"] = token[1]
            request = Request(url, data=urlencode(params).encode(), headers={"Referer": url})
            with client.open(request, timeout=45) as response:
                document = response.read().decode()
            table = re.search(r'<table\b[^>]*id="table_id"[^>]*>.*?</table>', document, re.S | re.I)
            if not table:
                raise ValueError(f"Missing Commerce {flow} table for {month}")
            parse_report(table[0], month)
            return f"{flow}/{month}", table[0]
        except HTTPError as exc:
            if exc.code not in (419, 429, 500, 502, 503, 504) or attempt == 2:
                raise
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
        sleep(2 ** attempt)


def parse_report(document, month):
    table = TableRows()
    table.feed(document)
    if not any("Values in US$ Millions" in cell for row in table.rows for cell in row):
        raise ValueError("Unexpected Commerce currency or units")
    header = next((row for row in table.rows if row[0] == "Commodity"), [])
    total = next((row for row in table.rows if row[0] == "Total"), [])
    if len(header) != 5 or len(total) != 5:
        raise ValueError(f"Missing Commerce totals for {month}")
    name = calendar.month_name[month.month]
    values = {}
    for col, period in ((1, month - 12), (2, month)):
        if header[col].strip().removesuffix(" (P)") not in (f"Apr-{name} {period.year}", f"{name} {period.year}"):
            raise ValueError(f"Unexpected Commerce report period {header[col]!r} for {month}")
        if total[col]:
            values[period] = float(total[col].replace(",", ""))
    if month not in values:
        raise ValueError(f"Missing current Commerce value for {month}")
    return values


def fetch_trade(prior=None):
    documents = dict(prior or {})
    form = fetch_bytes(url_for("export")).decode()
    end_label = re.search(r"Data available from January 2010 to\s+([A-Za-z]+ \d{4})", form)
    if not end_label:
        raise ValueError("Commerce coverage statement missing")
    end = pd.Period(end_label[1], freq="M")
    # Each report contains both the selected month and the previous year's comparator.
    months = pd.period_range("2010-01", end, freq="M")
    jobs = []
    for flow in FLOWS:
        covered = set()
        for month in reversed(months):
            if month in covered:
                continue
            key = f"{flow}/{month}"
            if key not in documents or month >= end - 12:
                jobs.append((flow, month))
            covered.update((month, month - 12))
    with ThreadPoolExecutor(max_workers=4) as pool:
        documents.update(pool.map(fetch_report, jobs))
    return documents


def build_trade(documents):
    flows = {}
    for flow in FLOWS:
        totals = {}
        for key, document in sorted(documents.items()):
            kind, label = key.split("/")
            if kind == flow:
                totals.update(parse_report(document, pd.Period(label, freq="M")))
        cumulative = pd.Series(totals, dtype=float).sort_index().asfreq("M")
        cumulative = cumulative.reindex(pd.period_range(cumulative.index.min(), cumulative.index.max(), freq="M"))
        monthly = cumulative.diff()
        april = monthly.index.month == 4
        monthly.loc[april] = cumulative.loc[april]
        flows[flow] = monthly
    frame = pd.DataFrame(flows).loc["2010-02":]
    if frame.empty or frame.isna().any().any() or (frame < 0).any().any():
        raise ValueError("Missing or negative monthly merchandise flow")
    frame = frame / 1000
    frame["balance"] = frame.export - frame["import"]
    averages = frame.rolling(12, min_periods=12).mean().add_suffix("_12m")
    frame = frame.join(averages)
    rows = []
    for series, values in frame.items():
        flow = series.split("_")[0]
        note = "Monthly change in fiscal-year cumulative USD millions, divided by 1,000. April starts a new fiscal year."
        if flow == "balance":
            note += f" Exports less imports, using both source reports ({url_for('import')})."
        if series.endswith("_12m"):
            note += " Arithmetic mean of 12 consecutive monthly observations."
        url = url_for(flow if flow in FLOWS else "export")
        rows.extend([p.start_time.date().isoformat(), "trade_" + series, v, "USD billion", "monthly",
                     "Department of Commerce / DGCI&S", url, note] for p, v in values.dropna().items())
    return prepare(pd.DataFrame(rows, columns=COLUMNS))
