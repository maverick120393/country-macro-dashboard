"""Streamlit entry point for the Kellogg FINC-470 India Macro Monitor."""

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard.components import indicator_strip, masthead
from dashboard.theme import apply_theme, publication_chart
from dashboard.charts import CPI_CORE_NOTE, annotate_events, inflation_chart, oil_chart, rates_chart
from pipeline.sources.mospi import PORTAL
from pipeline.sources.ppac import MIX_NOTE, PAGE as PPAC_PAGE
from pipeline.sources.rbi import FX_NOTE, HANDBOOK, YIELD_NOTE
from pipeline.transforms import inr_oil_price, monthly_policy, yield_comparison

st.set_page_config(page_title="India Macro Monitor", layout="wide")
apply_theme()
cpi_path = Path(__file__).parent / "data/processed/cpi.csv"
metadata_path = cpi_path.parent.parent / "metadata.json"
metadata = json.loads(metadata_path.read_text()) if metadata_path.exists() else {}


def show_stale(series, label):
    record = metadata.get(series, {})
    if record.get("validation", {}).get("stale"):
        st.caption(f"Stale · {label} through {pd.Timestamp(record['latest_obs']):%B %Y}.")


if cpi_path.exists():
    masthead(metadata, cpi_path.parent)
    indicator_strip(cpi_path.parent)
    window = st.segmented_control("History", ["5Y", "10Y", "Max"], default="5Y",
                                  selection_mode="single", key="history")
    cpi = pd.read_csv(cpi_path)
    with st.container(key="healthy"):
        st.header("Is the economy healthy?", anchor="health")
        left, right = st.columns(2, gap="large")
        gdp_path = cpi_path.parent / "gdp.csv"
        if gdp_path.exists():
            gdp = pd.read_csv(gdp_path, parse_dates=["date"]).set_index("date")
            with left:
                st.subheader("Real GDP growth")
                st.html(f'<div class="chart-val">{gdp.value.iloc[-1]:.1f}%</div><div class="chart-label">{gdp.fiscal_quarter.iloc[-1]}</div>')
                st.caption("Real GDP, YoY % (computed from MoSPI constant-price levels), quarterly, FY2012-13 onward.")
                chart = rates_chart(gdp.value.to_frame("Real GDP growth"), window or "5Y", "% year over year")
                breaks = gdp.index[gdp.base_year.ne(gdp.base_year.shift())][1:]
                for day in breaks:
                    if chart.data[0].x[0] <= day <= chart.data[0].x[-1]:
                        chart.add_vline(x=day, line_dash="dash", line_color="#888888")
                        chart.add_annotation(x=day, y=1, yref="paper", text="GDP base changed", showarrow=False)
                annotate_events(chart, gdp.value, {
                    "2020-04-01": "National lockdown",
                    "2020-07-01": "Reopening narrowed the contraction",
                    "2021-04-01": "Comparison with the lockdown quarter",
                    "2021-07-01": "The year-earlier comparison strengthened",
                    "2022-04-01": "Recovery from the second-wave quarter",
                })
                st.plotly_chart(publication_chart(chart, "% YoY"), width="stretch", config={"displayModeBar": False})
                st.caption(f"{gdp.fiscal_quarter.iloc[-1]} · {gdp.value.iloc[-1]:.1f}% YoY · "
                           f"[MoSPI quarterly levels]({gdp.source_url.iloc[-1]})")

        with right:
            st.subheader("Inflation")
            headline = cpi.loc[cpi.series.eq("cpi_headline_yoy")].iloc[-1]
            st.html(f'<div class="chart-val">{headline.value:.2f}%</div><div class="chart-label">Headline · {pd.Timestamp(headline.date):%B %Y}</div>')
            st.caption("All-India Combined CPI · year-over-year change, monthly.")
            st.plotly_chart(publication_chart(inflation_chart(cpi, window or "5Y"), "% YoY"),
                            width="stretch", config={"displayModeBar": False})
            st.caption(CPI_CORE_NOTE)
            st.caption("Missing vehicle-fuel observations leave gaps in March–May 2020 and in "
                       "the corresponding year-over-year comparisons in March–May 2021.")
            latest = pd.to_datetime(cpi.date.max()).strftime("%B %Y")
            st.caption(f"Monthly · Latest observation {latest} · Headline CPI and weighted core, "
                       f"year-over-year change · [MoSPI / NSO]({PORTAL})")
else:
    st.info("The first verified data release is pending.")

if cpi_path.exists() and all((cpi_path.parent / f"{name}.csv").exists() for name in ("india_10y", "repo")):
    st.header("Is monetary policy credible?", anchor="policy")
    repo = pd.read_csv(cpi_path.parent / "repo.csv")
    yields = pd.read_csv(cpi_path.parent / "india_10y.csv", parse_dates=["date"])
    # Limit carry-forward to the final month covered by this committed release.
    policy = monthly_policy(repo, cpi, max(repo.date.max(), cpi.date.max()))
    policy.columns = ["Repo rate", "Real policy rate"]
    policy["India 10-year"] = yields.set_index("date").value
    with st.container(border=True):
        st.subheader("Policy rates and the government bond yield")
        st.caption("India · month-end · percent per annum")
        show_stale("india_10y", "RBI Handbook yield")
        st.plotly_chart(rates_chart(policy, window or "5Y", "%"), width="stretch")
        st.caption(YIELD_NOTE)
        st.caption(f"Ten-year yield through {yields.date.max():%B %Y}. "
                   f"Real policy rate through {policy['Real policy rate'].last_valid_index():%B %Y}, "
                   f"calculated as the month-end repo rate less that month’s headline CPI inflation. "
                   f"[RBI repo history]({HANDBOOK}) · [RBI yields]({yields.source_url.iloc[-1]}) · "
                   f"[MoSPI CPI]({PORTAL})")

derived_path = cpi_path.parent / "derived.csv"
if derived_path.exists():
    derived = pd.read_csv(derived_path, parse_dates=["date"])
    st.header("Can India pay its way with the rest of the world?", anchor="external")
    rer = derived.loc[derived.series == "rer"].set_index("date")
    with st.container(border=True):
        st.subheader("The rupee in real terms")
        show_stale("rer", "RER inputs")
        figure = rates_chart(rer.value.asfreq("MS").to_frame("Real exchange rate"),
                             st.session_state.get("history") or "5Y", "Sample mean = 100")
        figure.add_hline(y=100, line_dash="dash")
        st.plotly_chart(figure, width="stretch")
        st.caption(f"Monthly · Through {rer.index[-1]:%B %Y} · Above 100 means the rupee is expensive "
                   "relative to its sample history. Below 100 means it is cheap relative to that history.")
        st.caption("October 2025 is blank because BLS could not publish the all-items US CPI "
                   "during the federal shutdown. [BLS shutdown notice](https://www.bls.gov/cpi/additional-resources/2025-federal-government-shutdown-impact-cpi-faq.htm)")
        st.caption(FX_NOTE)
        st.caption(f"Reciprocal of ₹ per US dollar × India CPI / US CPI, rebased to mean 100. "
                   f"[RBI]({rer.source_url.iloc[-1]}) · [MoSPI]({PORTAL}) · "
                   "[BLS](https://data.bls.gov/timeseries/CUUR0000SA0)")
    trade_path = cpi_path.parent / "trade.csv"
    if trade_path.exists():
        trade = pd.read_csv(trade_path, parse_dates=["date"])
        averaged = trade.loc[trade.series.str.endswith("_12m")].pivot(index="date", columns="series", values="value")
        with st.container(border=True):
            st.subheader("Goods trade balance")
            st.plotly_chart(rates_chart(averaged.rename(columns={"trade_export_12m": "Exports",
                "trade_import_12m": "Imports", "trade_balance_12m": "Balance"}),
                st.session_state.get("history") or "5Y", "USD billion"), width="stretch")
            st.caption(f"Monthly · 12-month moving average · Through {averaged.index[-1]:%B %Y} · "
                       "[DGCI&S exports](https://tradestat.commerce.gov.in/ftpa/export_commodity_group_new) · "
                       "[DGCI&S imports](https://tradestat.commerce.gov.in/ftpa/import_commodity_group_new)")

weo_path = cpi_path.parent / "weo.csv"
if weo_path.exists():
    fiscal = pd.read_csv(weo_path, parse_dates=["date"])
    st.header("Is the government solvent?", anchor="fiscal")
    for key, label in (("govt_debt", "General government gross debt"), ("fiscal_balance", "Fiscal balance")):
        values = fiscal.loc[fiscal.series == key].set_index("date")
        with st.container(border=True):
            st.subheader(label)
            actuals = values.loc[values.status.eq("actual")]
            estimates = values.loc[values.status.ne("actual")]
            visible_window = st.session_state.get("history") or "5Y"
            start = actuals.index[-1] - pd.DateOffset(years={"5Y": 5, "10Y": 10}.get(visible_window, 100))
            plotted = pd.concat([actuals.value.rename("Actual"), pd.concat([actuals.value.tail(1),
                                 estimates.value]).rename("Estimate / projection")], axis=1).loc[start:]
            figure = rates_chart(plotted, "Max", "% of GDP")
            annotate_events(figure, values.value, {"2020-04-01": "Pandemic fiscal support and lower output"})
            figure.add_vline(x=estimates.index[0], line_dash="dash")
            figure.update_xaxes(tickmode="array", tickvals=plotted.index[::max(1, len(plotted)//7)],
                                ticktext=values.fiscal_year.loc[plotted.index[::max(1, len(plotted)//7)]])
            st.plotly_chart(figure, width="stretch")
            st.caption(f"Annual · Latest actual {actuals.fiscal_year.iloc[-1]} · "
                       f"Estimates and projections through {estimates.fiscal_year.iloc[-1]} · "
                       "[IMF World Economic Outlook](https://data.imf.org/en/datasets/IMF.RES:WEO)")

treasury_path = cpi_path.parent / "treasury.csv"
india_path = cpi_path.parent / "india_10y.csv"
if treasury_path.exists() and india_path.exists():
    st.header("What do markets think?", anchor="markets")
    us = pd.read_csv(treasury_path)
    india = pd.read_csv(india_path)
    comparison = yield_comparison(india, us)
    comparison.index = pd.to_datetime(comparison.index)
    with st.container(border=True):
        st.subheader("India–US 10-year yield spread")
        st.caption("Government bond yields · month-end")
        show_stale("yield_spread", "Matched yields")
        st.plotly_chart(rates_chart(comparison.spread.to_frame("India minus US"),
                                    st.session_state.get("history") or "5Y", "Percentage points"),
                        width="stretch")
        st.caption(f"Through {comparison.index[-1]:%B %Y} · Gross yield ratio "
                   f"{comparison.ratio.iloc[-1]:.4f} · (1 + India yield) / (1 + US yield), "
                   "with yields in decimal form. The spread includes currency, inflation and "
                   "term premia alongside credit risk.")
        st.caption(YIELD_NOTE)
        st.caption(f"[RBI Handbook]({india.source_url.iloc[-1]}) · [US Treasury]({us.source_url.iloc[-1]})")

oil_path = cpi_path.parent / "oil.csv"
if oil_path.exists():
    st.header("Swing factor: What could knock India off course?", anchor="oil")
    oil = pd.read_csv(oil_path)
    with st.container(border=True):
        st.subheader("Indian basket crude")
        st.plotly_chart(oil_chart(oil, st.session_state.get("history") or "5Y"), width="stretch")
        recent = oil.iloc[-1]
        st.caption(f"Monthly average · {pd.Timestamp(recent.date):%B %Y} · "
                   f"USD {recent.value:.2f} per barrel · [PPAC]({PPAC_PAGE})")
        st.caption(MIX_NOTE)

        fx_path = cpi_path.parent / "fx.csv"
        if fx_path.exists():
            fx = pd.read_csv(fx_path)
            show_stale("oil_inr", "INR conversion inputs")
            converted = inr_oil_price(oil, fx).to_frame()
            converted.index = pd.to_datetime(converted.index)
            fig = rates_chart(converted, st.session_state.get("history") or "5Y", "₹ per barrel")
            annotate_events(fig, converted.iloc[:, 0], {"2026-03-01": "Supply disruption and new basket mix",
                                                       "2026-06-01": "Crude prices fell during the June ceasefire",
                                                       "2026-11-01": "Gulf exports recovered from earlier disruptions"})
            st.plotly_chart(fig, width="stretch")
            st.caption(f"USD per barrel × ₹ per US dollar · Through {converted.index[-1]:%B %Y} · "
                       f"₹{converted.iloc[-1, 0]:,.2f} per barrel · [RBI FX]({fx.source_url.iloc[-1]})")
            st.caption(FX_NOTE)
