"""India Macro Monitor reads only the committed release."""

import json
from functools import partial
from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard.charts import (CPI_CORE_NOTE, dated_marker, fiscal_chart, gdp_chart,
                              inflation_chart, oil_chart, rates_chart)
from dashboard.components import evidence_sections, card_footer as render_footer, card_title, indicator_strip, masthead, number
from dashboard.theme import apply_theme, publication_chart
from pipeline.sources.mospi import PORTAL
from pipeline.sources.ppac import MIX_NOTE, PAGE as PPAC
from pipeline.sources.rbi import FX_NOTE, YIELD_NOTE
from pipeline.transforms import gdp_average

DATA = Path(__file__).resolve().parent / "data"
SHUTDOWN = "https://www.bls.gov/cpi/additional-resources/2025-federal-government-shutdown-impact-cpi-faq.htm"
BLS = "https://data.bls.gov/timeseries/CUUR0000SA0"
WEO = "https://data.imf.org/en/datasets/IMF.RES:WEO"
TREASURY = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve"


def render(fig, units):
    st.plotly_chart(publication_chart(fig, units), width="stretch", config={"displayModeBar": False})


def section(anchor, title):
    block = st.container(key=f"section_{anchor}")
    block.header(title, anchor=anchor)
    return block


def selected(frame, *series):
    return frame.loc[frame.series.isin(series)]


def wide(rows, labels, frequency):
    frame = rows.pivot(index="date", columns="series", values="value")
    return frame[list(labels)].rename(columns=labels).asfreq(frequency)


def month(row):
    return row.date.strftime("%b %Y")


st.set_page_config(page_title="India Macro Monitor", layout="wide")
apply_theme()
data = {f.stem: pd.read_csv(f, parse_dates=["date"]) for f in (DATA / "processed").glob("*.csv")}
metadata = json.loads((DATA / "metadata.json").read_text())
readings = json.loads((DATA / "processed/readings.json").read_text())
states = masthead(metadata, DATA)
card_footer = partial(render_footer, states=states)
indicator_strip(data, states)
window = st.segmented_control("History", ["5Y", "10Y", "Max"], default="5Y", key="history") or "5Y"

health = section("health", "Is the economy healthy?")
growth, prices = health.columns(2, gap="large")
gdp = data["gdp"]
latest = gdp.iloc[-1]
with growth:
    card_title("Real GDP growth", f"{number(latest.value, 1)}%", latest.fiscal_quarter)
    st.caption("Real GDP, YoY % (computed from MoSPI constant-price levels), quarterly, FY2012-13 onward.")
    render(gdp_chart(gdp, window), "% YoY")
    card_footer("gdp", "% YoY", "Quarterly", [("MoSPI", latest.source_url)], latest.fiscal_quarter,
                "Same-base growth", [f"The dotted line is the {gdp_average(gdp):.1f}% arithmetic mean of quarterly YoY growth "
                "from FY2012-13 onward, excluding FY2020-21 and FY2021-22. The average stays fixed across history windows.",
                "The base changes from 2011-12 to 2022-23 in Q1 FY2023-24. Each quarter uses a prior-year comparator on the same base."], gdp, readings["gdp"])

cpi = data["cpi"]
latest = selected(cpi, "cpi_headline_yoy").iloc[-1]
with prices:
    card_title("Inflation", f"{number(latest.value)}%", f"Headline · {month(latest)}")
    st.caption("All-India Combined CPI · Core (computed, RBI definition)")
    render(inflation_chart(cpi, window), "% YoY")
    card_footer("inflation", "% YoY", "Monthly", [("MoSPI", PORTAL)], month(latest), "Headline / weighted core",
                [CPI_CORE_NOTE, "Core excludes food and household and transport fuels. Missing vehicle-fuel indices leave gaps in March–May 2020 "
                 "and in the corresponding YoY comparisons in March–May 2021.",
                 "The January 2026 dashed line marks the 2024 basket. Only same-basket YoY growth rates are joined."], cpi, readings["inflation"])

derived = data["derived"]
yields = data["india_10y"]
rbi_yield = yields.source_url.iloc[-1]
rbi_fx = data["fx"].source_url.iloc[-1]
policy = section("policy", "Is monetary policy credible?")
with policy:
    rows = pd.concat([selected(derived, "repo_month_end", "real_policy"), yields])
    rates = wide(rows, {"repo_month_end":"Repo", "india_10y":"India 10Y", "real_policy":"Real repo"}, "ME")
    real = selected(rows, "real_policy").iloc[-1]
    decision = data["repo"].iloc[-1]
    card_title("Policy rates and the 10-year yield", f"{number(decision.value)}%",
               f"Current repo rate · effective {decision.date:%-d %b %Y}")
    st.caption("Month-end · policy rate, real policy rate and government bond yield")
    fig = rates_chart(rates, window, "%")
    fig.add_scatter(x=[decision.date], y=[decision.value], mode="markers", name="Repo decision",
                    marker=dict(symbol="circle-open", size=11, line_width=2, color="#B1774D"),
                    hovertemplate="Decision effective %{x|%d %b %Y} · %{y:.2f}%<extra></extra>")
    fig.add_annotation(x=decision.date, y=decision.value, text=f"{decision.value:.2f}% ({decision.date:%-d %b})",
                       showarrow=True, ax=-45, ay=-48, arrowhead=0, arrowwidth=1, arrowcolor="#B1774D",
                       standoff=7, bgcolor="#142225" if st.context.theme.type == "dark" else "#FAF8F3", font_size=11)
    fig.update_xaxes(range=[pd.Timestamp(fig.data[0].x[0]), max(decision.date, rates.index[-1])])
    render(fig, "% / pp")
    card_footer("policy", "% / pp", "Month-end", [("RBI", rbi_yield), ("MoSPI", PORTAL)], f"{rates.index[-1]:%b %Y}",
                "Repo less headline CPI", [YIELD_NOTE, f"The real rate uses the month-end repo less the same month’s headline CPI YoY. "
                f"Its latest observation is {month(real)}. The repo tile also includes decisions after the last completed month. The open circle marks the latest decision."], pd.concat([rows, data["repo"]]), readings["policy"])

external = section("external", "Can India pay its way with the rest of the world?")
currency, goods = external.columns(2, gap="large")
with currency:
    rows = selected(derived, "rer")
    last = rows.iloc[-1]
    card_title("The rupee in real terms", number(last.value, 1), f"Real exchange rate index · {month(last)}")
    fig = rates_chart(wide(rows, {"rer":"Rupee"}, "MS"), window, "Mean = 100")
    fig.add_hrect(y0=90, y1=110, fillcolor="rgba(62,151,124,.13)", line_width=0, layer="below")
    fig.add_hline(y=100, line_width=1, line_dash="dot")
    dated_marker(fig, "2013-05-01", "Taper tantrum", anchor="left")
    dated_marker(fig, "2016-11-01", "Demonetisation", y=1.13, anchor="left")
    render(fig, "Mean = 100")
    with st.expander("Nominal exchange rate · ₹ per US dollar"):
        fx = data["fx"]
        st.caption(f"RBI monthly average · {month(fx.iloc[-1])} · ₹{fx.value.iloc[-1]:.2f} per US dollar")
        render(rates_chart(wide(fx, {"inr_per_usd":"₹ per US dollar"}, "MS"), window, "₹ per US dollar"), "₹ / US$")
    card_footer("rer", "Index", "Monthly", [("RBI", rbi_fx), ("MoSPI", PORTAL), ("BLS", BLS)], month(last),
                "Mean = 100 · ₹ per US dollar", [FX_NOTE, "Invert ₹ per US dollar, multiply by India CPI / US CPI and rebase "
                "to a full-sample mean of 100. Above 100 indicates a historically expensive rupee and below 100 a cheap rupee.",
                f"October 2025 is blank because BLS could not publish the US all-items CPI during the shutdown. [BLS notice]({SHUTDOWN})"], rows, readings["rer"])

with goods:
    trade = data["trade"]
    names = {"trade_export_12m":"Exports", "trade_import_12m":"Imports", "trade_balance_12m":"Balance"}
    average = wide(selected(trade, *names), names, "MS").loc["2012":]
    last = selected(trade, "trade_balance_12m").iloc[-1]
    card_title("Goods trade balance", f"{number(last.value)} $bn", f"12-month average · {month(last)}")
    fig = rates_chart(average, window, "USD billions")
    monthly = selected(trade, "trade_balance").set_index("date").loc[fig.data[0].x[0]:]
    fig.add_bar(x=monthly.index, y=monthly.value, name="Monthly balance", zorder=-1,
                marker_color="rgba(123,133,140,.45)", hovertemplate="Monthly balance · %{y:.2f} $bn<extra></extra>")
    render(fig, "$bn")
    card_footer("trade", "USD bn", "Monthly", [("DGCI&S exports", selected(trade, "trade_export").source_url.iloc[-1]),
                ("imports", selected(trade, "trade_import").source_url.iloc[-1])], month(last), "12-month mean",
                ["Balance is merchandise exports less imports. Bars show the monthly balance. Each line averages twelve consecutive monthly flows. "
                 "The download includes the original monthly flows and their moving averages."], trade, readings["trade"])

fiscal = section("fiscal", "Is the government solvent?")
for col, key, title in zip(fiscal.columns(2, gap="large"), ("govt_debt", "fiscal_balance"),
                          ("General government gross debt", "Fiscal balance"), strict=True):
    with col:
        rows = selected(data["weo"], key)
        actual = rows.loc[rows.status.eq("actual")].iloc[-1]
        vintage = pd.Timestamp(metadata[key]["validation"]["freshness_anchor"]).strftime("%B %Y")
        publisher = f"IMF WEO, {vintage}"
        card_title(title, f"{number(actual.value, 1)}%", f"Share of GDP · {actual.fiscal_year} actual · {publisher}")
        render(fiscal_chart(rows, window), "% of GDP")
        card_footer(key, "% GDP", "Annual", [(publisher, WEO)], f"{actual.fiscal_year} actual",
                    "April–March FY", [f"The IMF labels the year by its April start. The dotted divider marks the first estimate. "
                    f"The dashed segment includes staff estimates and projections through {rows.fiscal_year.iloc[-1]}."], rows, readings[key])

markets = section("markets", "What do markets think?")
with markets:
    rows = selected(derived, "yield_spread", "yield_ratio")
    spread = selected(rows, "yield_spread").iloc[-1]
    ratio = selected(rows, "yield_ratio").iloc[-1]
    card_title("India–US 10-year yield spread", f"{number(spread.value)} pp", f"Gross yield ratio {ratio.value:.4f} · {month(ratio)}")
    st.caption("Month-end · India 10-year government yield less US Treasury 10-year par yield")
    fig = rates_chart(wide(rows, {"yield_spread":"Spread"}, "ME"), window, "pp")
    dated_marker(fig, "2013-05-31", "Taper tantrum", anchor="left")
    render(fig, "pp")
    card_footer("spread", "pp / ratio", "Month-end", [("RBI", rbi_yield), ("US Treasury", TREASURY)], month(spread),
                "India − US", [YIELD_NOTE, "Use RBI’s reported month-end yield and the last available US trading day of that calendar month. "
                "The gross yield ratio is (1 + India yield) / (1 + US yield), with yields in decimals.",
                "Currency, inflation, term premia and credit risk all influence this cross-currency spread."], rows, readings["spread"])

oil_section = section("oil", "Swing factor: What could knock India off course?")
for col, unit, all_rows in zip(oil_section.columns(2, gap="large"), ("USD", "INR"),
                              (data["oil"], selected(derived, "oil_inr")), strict=True):
    with col:
        last = all_rows.iloc[-1]
        dollar = unit == "USD"
        symbol = "$" if dollar else "₹"
        card_title(f"Indian basket crude in {unit}", f"{symbol}{number(last.value)}", f"Per barrel · {month(last)}")
        render(oil_chart(all_rows, window), f"{symbol}/bbl")
        sources = [("PPAC", PPAC)] if dollar else [("PPAC", PPAC), ("RBI", rbi_fx)]
        card_footer(f"oil-{unit.lower()}", f"{unit}/bbl", "Monthly", sources, month(last),
                    "Monthly average" if dollar else "USD/bbl × ₹ per US dollar",
                    [MIX_NOTE] if dollar else [MIX_NOTE, FX_NOTE, "Multiply the PPAC price by the same month's average exchange rate."], all_rows, readings[f"oil-{unit.lower()}"])


evidence_sections(DATA)
