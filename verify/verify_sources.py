"""Compare release cells with publisher snapshots and independently reconstructed values."""

import argparse
import json
from datetime import datetime, timezone
from math import isclose

import pandas as pd

from pipeline.refresh import DATA, read_raw
from pipeline.sources import commerce, imf, mospi, ppac, rbi, ustreasury
from pipeline.sources.bls import API as BLS

REPORT = DATA.parent / "docs/verification.md"
MARKER = "<!-- verified publisher snapshot -->"


def monthly(series):
    result = pd.Series(series, dtype=float).sort_index()
    result.index = pd.to_datetime(result.index).to_period("M").to_timestamp()
    return result


def source_values(root):
    values = {}
    # The low-level table parsers select publisher cells. Rebuild the comparisons
    # here without reading processed inputs or calling the dashboard transforms.
    repo = read_raw(root, "repo")
    decisions = rbi.handbook_rates(repo[rbi.HANDBOOK])
    for url, html in repo.items():
        if url != rbi.HANDBOOK:
            day, rate = rbi.resolution_rate(html)
            decisions[day] = rate
    events = pd.Series(decisions).sort_index()
    events.index = pd.to_datetime(events.index)
    values["rbi_repo"] = events
    for name, key, parse, recent_key, recent_parser in (
        ("fx", "inr_per_usd", rbi.parse_fx, "daily", rbi.monthly_fx),
        ("india_10y", "india_10y", rbi.parse_yield, "dbie", rbi.parse_dbie_yield),
    ):
        raw = read_raw(root, name)
        cells = {}
        for url in sorted(raw["handbook"], key=lambda u: int(u.split("id=")[-1])):
            cells.update(parse(raw["handbook"][url]))
        latest = max(cells)
        cells.update({d: v for d, v in recent_parser(raw[recent_key]).items() if d > latest})
        values[key] = monthly(cells)
    bls = {}
    for reply in read_raw(root, "us_cpi").values():
        for r in reply["Results"]["series"][0]["data"]:
            if r["period"] != "M13" and r["value"] != "-":
                bls[f"{r['year']}-{r['period'][1:]}-01"] = float(r["value"])
    values["us_cpi_u"] = monthly(bls)
    daily = pd.concat([ustreasury.parse_treasury(xml) for xml in read_raw(root, "treasury").values()])
    daily = daily.set_index(pd.to_datetime(daily.date)).value.sort_index()
    values["us_10y"] = daily.resample("MS").last()
    values["yield_spread"] = values["india_10y"] - values["us_10y"]
    values["yield_ratio"] = (100 + values["india_10y"]) / (100 + values["us_10y"])

    prices, _ = ppac.parse_history(root / "raw/ppac_historical.xlsx")
    for fy, table in read_raw(root, "oil").items():
        records = table.values() if isinstance(table, dict) else table
        row = next(r for r in records if r["title"].strip() == fy[:5]+fy[-2:])
        start = pd.Period(fy[:4]+"-04", "M")
        for i in range(12):
            period = start + i
            cell = row[period.strftime("%B").lower()]
            if cell not in (None, ""):
                prices[period] = float(cell)
    values["indian_basket_usd"] = monthly({p.start_time: v for p,v in prices.items()})
    values["oil_inr"] = values["indian_basket_usd"] * values["inr_per_usd"]

    components = mospi.parse_cpi(read_raw(root, "cpi")).sort_values("back", ascending=False)
    weights = pd.read_csv(root / "reference/cpi_weights.csv", dtype={"basket": str})
    by_base = {}
    for basket, rows in components.groupby("basket"):
        unique = rows.drop_duplicates(["date","component"], keep="last")
        indices = unique.pivot(index="date", columns="component", values="index").asfreq("MS")
        w = weights.loc[weights.basket.eq(basket)].set_index("component").value
        residual = 100 * indices.general
        for component, weight in w.items():
            residual = residual - indices[component] * weight
        core = residual / (100-w.sum())
        published = rows.loc[rows.component.eq("general")].dropna(subset="inflation").drop_duplicates("date", keep="last")
        headline = published.set_index("date").inflation.combine_first(100*(indices.general / indices.general.shift(12)-1))
        by_base[basket] = (indices.general, headline, 100*(core/core.shift(12)-1))
    for i, key in [(1,"cpi_headline_yoy"), (2,"cpi_core_yoy")]:
        values[key] = pd.concat([by_base["2012"][i].loc[:"2025-12"], by_base["2024"][i].loc["2026":]])
    factor = pd.read_csv(root / "reference/cpi_link.csv").value.item()
    linked = by_base["2024"][0].combine_first(by_base["2012"][0] * factor)
    values["india_cpi_linked"] = linked
    raw_rer = (linked / values["us_cpi_u"] / values["inr_per_usd"]).loc["2012":].dropna()
    values["rer"] = raw_rer / raw_rer.mean() * 100
    months = pd.date_range("2012-01-01", pd.Timestamp.now().normalize(), freq="MS")
    effective = events.asof(months + pd.offsets.MonthEnd(0))
    effective.index = months
    values["repo_month_end"] = effective
    values["real_policy"] = effective - values["cpi_headline_yoy"]

    docs = read_raw(root, "trade")
    for flow in commerce.FLOWS:
        totals = {}
        for key, html in sorted(docs.items()):
            name, period = key.split("/")
            if name == flow:
                totals.update(commerce.parse_report(html, pd.Period(period, "M")))
        amounts = {p.start_time: (v - (0 if p.month == 4 else totals[p-1])) / 1000
                   for p,v in totals.items() if p.month == 4 or p-1 in totals}
        values["trade_"+flow] = monthly(amounts)
    values["trade_balance"] = values["trade_export"] - values["trade_import"]
    for flow in ("export", "import", "balance"):
        values["trade_"+flow+"_12m"] = values["trade_"+flow].asfreq("MS").rolling(12).mean()

    levels = {}
    for page in read_raw(root, "gdp").values():
        for row in sorted(page["data"],key=lambda r:r["series"]):
            day = pd.Timestamp(int(row["year"][:4]), 4, 1) + pd.DateOffset(months=3*(int(row["quarter"][1])-1))
            key = (row["base_year"],day)
            if row["series"] == "Current" or key not in levels:
                levels[key] = float(row["constant_price"])
    for base in ("2011-12", "2022-23"):
        values["gdp_"+base] = pd.Series({day:100*(v/levels[(base, day-pd.DateOffset(years=1))]-1)
                            for (b,day),v in levels.items() if b==base and (base,day-pd.DateOffset(years=1)) in levels})
    weo = read_raw(root, "weo")
    for code, name in imf.SERIES.items():
        values[name] = pd.Series({pd.Timestamp(int(y),4,1): float(v) for y,v in weo["metadata"][code].items()
                                  if y.isdigit() and v not in ("",None,"n/a")})
    return values


def verify(root=DATA):
    values = source_values(root)
    evidence = []
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for file in sorted((root/"processed").glob("*.csv")):
        frame = pd.read_csv(file, parse_dates=["date"])
        for key, series in frame.groupby("series"):
            history = series[series.date.ge("2012-01-01")]
            picks = [history.iloc[0], series.iloc[-1]]
            if "status" in series:
                picks.insert(1, series[series.status.eq("actual")].iloc[-1])
            for row in picks:
                ref = values["gdp_"+row.base_year] if key == "gdp_yoy" else values[key]
                day = row.date if row.frequency != "monthly" else row.date.to_period("M").start_time
                expected = ref.get(day, float("nan"))
                fiscal = key in imf.SERIES.values()
                match = isclose(row.value, expected, rel_tol=0, abs_tol=.00051 if fiscal else 1e-8)
                links = [("Publisher", row.source_url)]
                if fiscal:
                    links = [("IMF workbook", read_raw(root, "weo")["metadata_url"])]
                if key == "rer":
                    links += [("India CPI", mospi.PORTAL), ("US CPI", BLS)]
                if key == "oil_inr":
                    links.append(("RBI FX", rbi.FX_ARCHIVE))
                if key in ("yield_ratio","yield_spread"):
                    links.append(("US Treasury", ustreasury.API + str(day.year)))
                if key == "real_policy":
                    links.append(("India CPI", mospi.PORTAL))
                if key.startswith("trade_balance"):
                    links.append(("Imports", commerce.url_for("import")))
                source = " · ".join(f"[{label}](<{url}>)" for label,url in links)
                evidence.append((key, row.date.date().isoformat(), row.value, expected, source, match, stamp))
    return evidence


def checked_rows(root=DATA):
    rows = verify(root)
    failures = [(k,d,v,s) for k,d,v,s,_,ok,_ in rows if not ok]
    if failures:
        raise ValueError(f"Source verification failures: {failures}")
    expected_ids = set(json.loads((root / "metadata.json").read_text()))
    if {row[0] for row in rows} != expected_ids:
        raise ValueError("Incomplete source verification coverage")
    return rows


def run(write=False):
    rows = checked_rows()
    fields = ["## Latest and historical source checks", "",
        "Checks use the archived responses for this release. For calculated series, the source-value column reconstructs the formula from publisher observations. Fiscal comparisons use the WEO workbook’s three-decimal cells, with a tolerance of 0.00051 percentage points. Other comparisons allow 0.00000001 in native units. Fiscal series also include the latest actual.", "",
        "| Series | Date | Dashboard value | Source value | Source URL | Match | Checked UTC |",
        "|---|---|---:|---:|---|---|---|"]
    for k, day, got, expected, url, ok, stamp in rows:
        fields.append(f"| {k} | {day} | {got:.8f} | {expected:.8f} | {url} | {'Yes' if ok else 'No'} | {stamp} |")
    if write:
        REPORT.write_text(REPORT.read_text().split(MARKER)[0].rstrip()+"\n\n"+MARKER+"\n"+"\n".join(fields)+"\n")
    print(f"{len(rows)} source comparisons passed across {len({row[0] for row in rows})} series.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    run(parser.parse_args().write)
