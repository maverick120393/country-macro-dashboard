"""Reproduce the publication's fixed-rule readings from committed observation tables."""

import argparse
import json
from pathlib import Path

import pandas as pd

from pipeline.transforms import gdp_average

DATA = Path(__file__).resolve().parents[1] / "data/processed"


def relative(gap, places=1, unit="pp"):
    # Match the words to the displayed precision, including rounded ties.
    if round(gap, places) == 0:
        return "level with"
    direction = "above" if gap > 0 else "below"
    return f"{abs(gap):,.{places}f}{unit if unit == '%' else ' ' + unit} {direction}"


def inflation_reading(value):
    if 2 <= value <= 6:
        return "Headline inflation is within the RBI tolerance band of 2–6%."
    limit, direction = (6, "upper") if value > 6 else (2, "lower")
    return f"Headline inflation is {relative(value-limit, 2)} the RBI’s {limit}% {direction} limit."


def trade_reading(balance):
    end = balance.index[-1]
    months = pd.date_range(end=end, periods=24, freq="MS")
    values = balance.reindex(months)
    if values.isna().any():
        return "The two-year trade comparison needs 24 consecutive monthly balances."
    change = values.iloc[12:].mean() - values.iloc[:12].mean()
    if round(change, 2) == 0:
        return "The average monthly goods balance was unchanged across the two twelve-month periods."
    direction = "improved" if change > 0 else "deteriorated"
    return (f"The average monthly goods balance {direction} by ${abs(change):,.2f}bn "
            f"in the twelve months to {end:%b %Y} compared with the preceding twelve months.")


def oil_reading(prices, name):
    last = prices.index[-1]
    prior = prices.get(last - pd.DateOffset(months=1))
    if pd.isna(prior):
        return f"The previous calendar month is unavailable for the {name} price comparison."
    gap = (prices.iloc[-1] / prior - 1) * 100
    return f"In {last:%B}, the {name} price was {relative(gap, unit='%')} its previous monthly average."


def build(data):
    results = {}

    def series(file, key, actual=False):
        rows = data[file].loc[data[file].series.eq(key)]
        if actual:
            rows = rows.loc[rows.status.eq("actual")]
        return rows.set_index("date").value.sort_index()

    def store(key, values, rule, output):
        results[key] = {"as_of": values.index[-1].date().isoformat(), "rule": rule, "output": output}

    gdp = series("gdp", "gdp_yoy")
    gap = gdp.iloc[-1] - gdp_average(data["gdp"])
    store("gdp", gdp, "Compare the latest quarterly YoY rate with the full-history average excluding FY2020-21 and FY2021-22.",
          f"Growth was {relative(gap)} the long-run quarterly average.")

    inflation = series("cpi", "cpi_headline_yoy")
    store("inflation", inflation, "Compare headline YoY with the inclusive 2–6% RBI tolerance band.",
          inflation_reading(inflation.iloc[-1]))

    real = series("derived", "real_policy")
    store("policy", real, "Compare the month-end repo rate with headline inflation for the same month.",
          f"In {real.index[-1]:%B %Y}, the month-end repo rate was {relative(real.iloc[-1], 2)} headline inflation.")

    rer = series("derived", "rer")
    store("rer", rer, "Compare the bilateral RER with its full-sample mean of 100.",
          f"The rupee’s real value was {relative(rer.iloc[-1]-100, unit='%')} its "
          f"{rer.index[0]:%Y}–{rer.index[-1]:%y} average.")

    balance = series("trade", "trade_balance")
    store("trade", balance, "Compare the mean monthly goods balance in the latest and preceding twelve complete months.",
          trade_reading(balance))

    for key, title, years in (("govt_debt", "Government debt", 5), ("fiscal_balance", "The fiscal balance", 1)):
        values = series("weo", key, actual=True)
        prior_date = values.index[-1] - pd.DateOffset(years=years)
        prior = values.get(prior_date)
        fy = f"FY{prior_date.year}-{(prior_date.year+1)%100:02}"
        output = f"The {fy} actual is unavailable for comparison."
        if pd.notna(prior):
            output = f"{title} as a share of GDP was {relative(values.iloc[-1] - prior, 1)} its {fy} level."
        store(key, values, f"Compare the latest actual with the actual for the fiscal year {years} "
              f"{'year' if years == 1 else 'years'} earlier, in percentage points of GDP.", output)

    spread = series("derived", "yield_spread")
    store("spread", spread, "Compare India’s month-end ten-year yield with the US ten-year yield for the same month.",
          f"At the end of {spread.index[-1]:%B}, India’s 10-year yield was {relative(spread.iloc[-1], 2)} the US yield.")

    for key, file, series_id, name in (("oil-usd", "oil", "indian_basket_usd", "dollar"),
                                       ("oil-inr", "derived", "oil_inr", "rupee")):
        values = series(file, series_id)
        store(key, values, "Compare with the previous calendar month in the same currency.", oil_reading(values, name))
    return results


def snapshot(directory=DATA):
    data = {file.stem: pd.read_csv(file, parse_dates=["date"]) for file in directory.glob("*.csv")}
    return json.dumps(build(data), ensure_ascii=False, indent=2) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Publish the reproducible readings snapshot.")
    args = parser.parse_args()
    path = DATA / "readings.json"
    expected = snapshot()
    if args.write:
        staged = path.with_suffix(".json.tmp")
        staged.write_text(expected, encoding="utf-8")
        staged.replace(path)
    elif path.read_text(encoding="utf-8") != expected:
        raise SystemExit("Stored readings differ from the committed observations.")
