"""RBI policy repo rate from the Handbook and subsequent MPC resolutions."""

import html
import re
from datetime import datetime
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

import pandas as pd

from pipeline.refresh import fetch_bytes, prepare
from pipeline.validate import COLUMNS

HANDBOOK = "https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23865"
MPC = "https://www.rbi.org.in/scripts/annualpolicy.aspx"


class TableRows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self.row = []
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        if tag in ("td", "th"):
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None:
            self.row.append(" ".join(" ".join(self.cell).split()))
            self.cell = None
        if tag == "tr" and self.row:
            self.rows.append(self.row)
            self.row = []


def handbook_rates(document):
    table = TableRows()
    table.feed(document)
    if ["Repo", "Reverse Repo"] not in table.rows:
        raise ValueError("Unrecognised RBI policy table header")
    rates = {}
    for cells in table.rows:
        if len(cells) == 8 and re.fullmatch(r"\d{2}-\d{2}-\d{4}", cells[0]):
            if cells[2] in ("-", "–", "—"):
                continue
            day = datetime.strptime(cells[0], "%d-%m-%Y").date().isoformat()
            if day in rates:
                raise ValueError(f"Duplicate handbook date {day}")
            rates[day] = float(cells[2])
    if not rates:
        raise ValueError("Missing repo rates in handbook")
    return rates


def resolution_rate(document):
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", document)).split())
    title = re.search(r"Date\s*:\s*([A-Za-z]{3} \d{1,2}, \d{4})\s+Monetary Policy Statement", text)
    decision = re.search(r"policy repo rate\b[^.;]{0,220}?\b(?:at|to)\s+(\d+(?:\.\d+)?)\s*per cent", text, re.I)
    if not (title and decision):
        raise ValueError("Could not identify the MPC release date and repo decision")
    return datetime.strptime(title[1], "%b %d, %Y").date().isoformat(), float(decision[1])


def fetch_repo(prior=None):
    # Preserve past fiscal-year resolutions when RBI rolls the archive forward.
    documents = dict(prior or {})
    documents[HANDBOOK] = fetch_bytes(HANDBOOK).decode("utf-8-sig")
    index = fetch_bytes(MPC).decode("utf-8-sig")
    links = re.findall(r'Resolution of the Monetary Policy Committee\s*\(MPC\)[^<]*<br\s*/?>\s*<dir>\s*<li>\s*<a href="([^"]+)"', index, re.I)
    if not links:
        raise ValueError("No MPC resolutions in the RBI archive")
    for link in dict.fromkeys(links):
        url = urljoin(MPC, html.unescape(link))
        if urlsplit(url).hostname not in ("www.rbi.org.in", "rbi.org.in"):
            raise ValueError(f"Unexpected MPC release host {url}")
        documents[url] = fetch_bytes(url).decode("utf-8-sig")
    return documents


def build_repo(documents):
    events = {d: (v, HANDBOOK) for d, v in handbook_rates(documents[HANDBOOK]).items()}
    for url, body in documents.items():
        if url == HANDBOOK:
            continue
        date, rate = resolution_rate(body)
        if date in events and rate != events[date][0]:
            raise ValueError(f"Conflicting RBI rates for {date}")
        events[date] = (rate, url)
    rows = [[day, "rbi_repo", rate, "% per annum", "event", "Reserve Bank of India", url,
             "Announced policy repo rate effective on the decision date."]
            for day, (rate, url) in sorted(events.items())]
    return prepare(pd.DataFrame(rows, columns=COLUMNS))

HANDBOOK_INDEX = "https://www.rbi.org.in/Scripts/AnnualPublications.aspx?head=Handbook%20of%20Statistics%20on%20Indian%20Economy"
VINTAGES = (15977, 17320, 19170, 19912, 21986, 24003)
PUBLICATIONS = "https://www.rbi.org.in/scripts/PublicationsView.aspx?id="
YIELD_NOTE = "Month-end yield of SGL transactions in government securities with ~10 years residual maturity (RBI). May differ by a few basis points from the single benchmark bond quoted in the press."


def fetch_yield():
    index = fetch_bytes(HANDBOOK_INDEX).decode("utf-8-sig")
    latest = re.search(r'href=["\']?PublicationsView\.aspx\?id=(\d+)["\']?>\s*Table\s+\d+\s*:\s*Month.end Yield of SGL Transactions in Government Dated Securities', index, re.I)
    if not latest:
        raise ValueError("Current RBI Handbook SGL table is missing")
    return {PUBLICATIONS + str(i): fetch_bytes(PUBLICATIONS + str(i)).decode("utf-8-sig")
            for i in dict.fromkeys((*VINTAGES, int(latest[1])))}


def parse_yield(document):
    table = TableRows()
    table.feed(document)
    fy = None
    values = {}
    for row in table.rows:
        if re.fullmatch(r"\d{4}-\d{2}", row[0]):
            fy = int(row[0][:4])
        elif fy is not None and row[0] == "10" and len(row) == 13:
            for offset, cell in enumerate(row[1:]):
                if cell in ("-", "–", "—", ""):
                    continue
                period = pd.Period(year=fy, month=4, freq="M") + offset
                date = period.end_time.date().isoformat()
                if date in values and values[date] != float(cell):
                    raise ValueError(f"Conflicting 10-year yields in RBI release for {date}")
                values[date] = float(cell)
    if not values:
        raise ValueError("No RBI ten-year SGL observations")
    return values


def build_yield(documents):
    by_month = {}
    # Newer published Handbook editions supersede overlapping older estimates.
    for url in sorted(documents, key=lambda u: int(u.split("id=")[1])):
        for date, value in parse_yield(documents[url]).items():
            if date >= "2012-01-01":
                by_month[date] = (value, url)
    rows = [[day, "india_10y", value, "% per annum", "monthly", "Reserve Bank of India", url,
             YIELD_NOTE] for day, (value, url) in sorted(by_month.items())]
    candidate = prepare(pd.DataFrame(rows, columns=COLUMNS))
    dates = pd.DatetimeIndex(candidate.observations.date)
    if not dates.equals(pd.date_range("2012-01-31", dates.max(), freq="ME")):
        raise ValueError("Missing month in RBI ten-year yield history")
    return candidate


FX_NOTE = "Monthly average of the official reference rate as published by RBI: FEDAI indicative rates to Apr 2012, RBI reference rate May 2012–9 Jul 2018, FBIL reference rate from 10 Jul 2018. Same concept throughout; no adjustment applied."


def fetch_fx():
    index = fetch_bytes(HANDBOOK_INDEX).decode("utf-8-sig")
    latest = re.search(r'href=["\']?PublicationsView\.aspx\?id=(\d+)["\']?>Table \d+ : Exchange Rate of the Indian Rupee[^<]+Monthly Average and end-Month Rates', index, re.I)
    if not latest:
        raise ValueError("Missing monthly exchange-rate table in RBI Handbook")
    vintages = (17341, 18667, 19933, 22006, 24030, int(latest[1]))
    return {PUBLICATIONS + str(i): fetch_bytes(PUBLICATIONS + str(i)).decode("utf-8-sig")
            for i in dict.fromkeys(vintages)}


def parse_fx(document):
    import calendar
    table = TableRows()
    table.feed(document)
    year = None
    values = {}
    if not any(row[1:3] == ["SDR", "US Dollar"] for row in table.rows):
        raise ValueError("Unexpected RBI currency column order")
    for cells in table.rows:
        if re.fullmatch(r"\d{4}", cells[0]) and not any(cells[1:]):
            year = int(cells[0])
        elif year and len(cells) == 11 and cells[0] in calendar.month_abbr[1:]:
            month = list(calendar.month_abbr).index(cells[0])
            day = f"{year}-{month:02d}-01"
            if day in values:
                raise ValueError(f"Duplicate RBI FX month {day}")
            values[day] = float(cells[3])
    if not values:
        raise ValueError("Missing monthly USD values in RBI Handbook")
    return values


def build_fx(documents):
    values = {}
    for url in sorted(documents, key=lambda u: int(u.split("id=")[1])):
        for day, value in parse_fx(documents[url]).items():
            if day >= "2012-01-01":
                values[day] = (value, url)
    dates = pd.DatetimeIndex(sorted(values))
    if not dates.equals(pd.date_range("2012-01-01", dates.max(), freq="MS")):
        raise ValueError("Missing month in RBI FX history")
    rows = [[d, "inr_per_usd", v, "₹ per US dollar", "monthly", "Reserve Bank of India", url, FX_NOTE]
            for d, (v, url) in sorted(values.items())]
    return prepare(pd.DataFrame(rows, columns=COLUMNS))
