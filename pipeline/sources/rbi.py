"""RBI policy repo rate from the Handbook and subsequent MPC resolutions."""

import html
import re
from time import sleep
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
    handbook = {PUBLICATIONS + str(i): fetch_bytes(PUBLICATIONS + str(i)).decode("utf-8-sig")
            for i in dict.fromkeys((*VINTAGES, int(latest[1])))}
    timeouts = []
    rows = fetch_dbie_yield(timeouts)
    return {"handbook": handbook, "dbie": rows, "dbie_timeouts": len(timeouts)}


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
    recent = documents.get("dbie")
    documents = documents.get("handbook", documents)
    by_month = {}
    # Newer published Handbook editions supersede overlapping older estimates.
    for url in sorted(documents, key=lambda u: int(u.split("id=")[1])):
        for date, value in parse_yield(documents[url]).items():
            if date >= "2012-01-01":
                by_month[date] = (value, url)
    overlap = None
    if recent is not None:
        overlap = extend_history(by_month, parse_dbie_yield(recent), DBIE, "2026-01-31")
    rows = [[day, "india_10y", value, "% per annum", "monthly", "Reserve Bank of India", url,
             YIELD_NOTE] for day, (value, url) in sorted(by_month.items())]
    candidate = prepare(pd.DataFrame(rows, columns=COLUMNS))
    dates = pd.DatetimeIndex(candidate.observations.date)
    if not dates.equals(pd.date_range("2012-01-31", dates.max(), freq="ME")):
        raise ValueError("Missing month in RBI ten-year yield history")
    if overlap:
        candidate.metadata["india_10y"]["overlap"] = overlap
    return candidate


FX_NOTE = "Monthly average of the official reference rate as published by RBI: FEDAI indicative rates to Apr 2012, RBI reference rate May 2012–9 Jul 2018, FBIL reference rate from 10 Jul 2018. Same concept throughout; no adjustment applied."


def fetch_fx():
    index = fetch_bytes(HANDBOOK_INDEX).decode("utf-8-sig")
    latest = re.search(r'href=["\']?PublicationsView\.aspx\?id=(\d+)["\']?>Table \d+ : Exchange Rate of the Indian Rupee[^<]+Monthly Average and end-Month Rates', index, re.I)
    if not latest:
        raise ValueError("Missing monthly exchange-rate table in RBI Handbook")
    vintages = (17341, 18667, 19933, 22006, 24030, int(latest[1]))
    handbook = {PUBLICATIONS + str(i): fetch_bytes(PUBLICATIONS + str(i)).decode("utf-8-sig")
            for i in dict.fromkeys(vintages)}
    return {"handbook": handbook, "daily": fetch_daily_fx()}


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
    daily = documents.get("daily")
    documents = documents.get("handbook", documents)
    values = {}
    for url in sorted(documents, key=lambda u: int(u.split("id=")[1])):
        for day, value in parse_fx(documents[url]).items():
            if day >= "2012-01-01":
                values[day] = (value, url)
    overlap = None
    if daily is not None:
        overlap = extend_history(values, monthly_fx(daily), FX_ARCHIVE, "2026-01-01")
    dates = pd.DatetimeIndex(sorted(values))
    if not dates.equals(pd.date_range("2012-01-01", dates.max(), freq="MS")):
        raise ValueError("Missing month in RBI FX history")
    rows = [[d, "inr_per_usd", v, "₹ per US dollar", "monthly", "Reserve Bank of India", url, FX_NOTE]
            for d, (v, url) in sorted(values.items())]
    result = prepare(pd.DataFrame(rows, columns=COLUMNS))
    if overlap:
        result.metadata["inr_per_usd"]["overlap"] = overlap
    return result


FX_ARCHIVE = "https://www.rbi.org.in/Scripts/ReferenceRateArchive.aspx"
DBIE = "https://data.rbi.org.in/DBIE/#/dbie/home"
SGL_TITLE = "Month-end Yield of SGL Transactions in Government Dated Securities for Various Maturities"


def extend_history(history, recent, url, first_check):
    """Check six common months at the two tables' published rounding precision."""
    end = max(history)
    freq = "MS" if first_check.endswith("-01") else "ME"
    months = pd.date_range(first_check, periods=6, freq=freq)
    checks = {}
    for d in months.strftime("%Y-%m-%d"):
        if d not in history or d not in recent:
            raise ValueError(f"Missing RBI overlap month {d}")
        difference = abs(recent[d] - history[d][0])
        if difference > 0.00005 + 1e-10:
            raise ValueError(f"Incompatible RBI observations for {d}: difference {difference}")
        checks[d] = {"handbook": history[d][0], "recent": recent[d], "absolute_difference": difference}
    for d, value in recent.items():
        if d > end:
            history[d] = (value, url)
    return {"handbook_through": end, "tolerance": 0.00005, "checks": checks,
            "max_absolute_difference": max(v["absolute_difference"] for v in checks.values())}


class ArchiveForm(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields = {}

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "input" and data.get("type") == "hidden" and data.get("name"):
            self.fields[data["name"]] = data.get("value", "")


def fetch_daily_fx():
    from urllib.request import build_opener, HTTPCookieProcessor, Request
    from urllib.parse import urlencode
    from http.cookiejar import CookieJar
    end = pd.Timestamp.now(tz="Asia/Kolkata").normalize().tz_localize(None).replace(day=1) - pd.Timedelta(days=1)
    tables = {}
    for year in range(2026, end.year + 1):
        start = pd.Timestamp(year, 1, 1)
        until = min(end, pd.Timestamp(year, 12, 31))
        client = build_opener(HTTPCookieProcessor(CookieJar()))
        with client.open(FX_ARCHIVE, timeout=60) as response:
            form = ArchiveForm()
            form.feed(response.read().decode("utf-8-sig"))
        form.fields.update(chkUSD="on", txtFromDate=start.strftime("%d/%m/%Y"),
                           txtToDate=until.strftime("%d/%m/%Y"), btnSubmit=" GO ")
        request = Request(FX_ARCHIVE, data=urlencode(form.fields).encode(), headers={"Referer": FX_ARCHIVE})
        with client.open(request, timeout=60) as response:
            document = response.read().decode("utf-8-sig")
        table = re.search(r'<table\b[^>]*class="tablebg"[^>]*>\s*<tr><td[^>]*><b>Date</b>.*?</table>',
                          document, re.I | re.S)
        if not table:
            raise ValueError("RBI daily USD reference-rate table missing")
        tables[until.date().isoformat()] = table[0]
    return tables


def monthly_fx(tables):
    quotes = {}
    for until, document in tables.items():
        table = TableRows()
        table.feed(document)
        if not table.rows or table.rows[0] != ["Date", "USD (INR / 1 USD)"]:
            raise ValueError("Unexpected reference-rate quotation")
        for day, value in table.rows[1:]:
            date = datetime.strptime(day, "%d/%m/%Y").date()
            if date in quotes or date.isoformat() > until or date.year != int(until[:4]):
                raise ValueError(f"Unexpected daily FX date {date}")
            quotes[date] = float(value)
    daily = pd.Series(quotes, dtype=float)
    daily.index = pd.to_datetime(daily.index)
    grouped = daily.sort_index().resample("MS")
    averages = grouped.mean()
    if averages.empty or (grouped.count() < 12).any() or averages.index.max().to_period("M") != pd.Period(max(tables), "M"):
        raise ValueError("RBI archive returned incomplete monthly FX coverage")
    return dict(zip(averages.index.strftime("%Y-%m-%d"), averages))


def fetch_dbie_yield(timeouts=None):
    """Retry a timed-out public report in a fresh browser. Keep validation errors fatal."""
    from playwright.sync_api import TimeoutError as BrowserTimeout

    for attempt in range(4):
        try:
            return _read_dbie_report()
        except BrowserTimeout as exc:
            if timeouts is not None:
                timeouts.append(attempt + 1)
            if attempt == 3:
                error = BrowserTimeout(f"DBIE timed out on all four attempts: {exc}")
                error.dbie_timeouts = attempt + 1
                raise error from exc
            delay = 5 * 2**attempt
            print(f"DBIE attempt {attempt + 1} timed out. Retrying in {delay}s.", flush=True)
            sleep(delay)


def _read_dbie_report():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.context.set_default_timeout(180000)
        page.goto(DBIE, wait_until="domcontentloaded")
        search = page.get_by_placeholder("Search", exact=True)
        search.fill("Yield of SGL Transactions")
        search.press("Enter")
        with page.expect_popup(timeout=180000) as opened:
            page.get_by_text(SGL_TITLE, exact=True).click()
        report = opened.value
        frame = report.frame_locator('iframe[name="openDocChildFrame"]')
        frame.get_by_text(SGL_TITLE, exact=True).first.wait_for(timeout=180000)
        grid = frame.get_by_text("10 Years", exact=True).first.locator("xpath=ancestor::table[1]")
        rows = grid.evaluate("(table) => Array.from(table.rows, r => Array.from(r.cells, c => c.innerText.trim()))")
        browser.close()
    return rows


def parse_dbie_yield(rows):
    if not rows or rows[0] != ["Year/Month", "Term to maturity"] or rows[1].count("10 Years") != 1:
        raise ValueError("Unexpected RBI SGL maturity table")
    col = rows[1].index("10 Years")
    result = {}
    for cells in rows[2:]:
        day = pd.Timestamp(datetime.strptime(cells[0], "%b-%Y")) + pd.offsets.MonthEnd(0)
        key = day.date().isoformat()
        if key in result:
            raise ValueError(f"Duplicate DBIE month {key}")
        result[key] = float(cells[col])
    return result
