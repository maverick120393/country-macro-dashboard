"""Streamlit entry point for the Kellogg FINC-470 India Macro Monitor."""

from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard.charts import CPI_CORE_NOTE, inflation_chart, oil_chart, rates_chart
from pipeline.sources.mospi import PORTAL
from pipeline.sources.ppac import MIX_NOTE, PAGE as PPAC_PAGE
from pipeline.sources.rbi import FX_NOTE, HANDBOOK, YIELD_NOTE
from pipeline.transforms import inr_oil_price, monthly_policy, yield_comparison

st.set_page_config(page_title="India Macro Monitor", layout="wide")
st.title("India Macro Monitor")
st.caption("Kellogg FINC-470 · International Finance")
cpi_path = Path(__file__).parent / "data/processed/cpi.csv"
if cpi_path.exists():
    window = st.segmented_control("History", ["5Y", "10Y", "Max"], default="5Y",
                                  selection_mode="single", key="history")
    cpi = pd.read_csv(cpi_path)
    st.header("Is the economy healthy?")
    gdp_path = cpi_path.parent / "gdp.csv"
    if gdp_path.exists():
        gdp = pd.read_csv(gdp_path, parse_dates=["date"]).set_index("date")
        with st.container(border=True):
            st.subheader("Real GDP growth")
            st.caption("Real GDP, YoY % (computed from MoSPI constant-price levels), quarterly, FY2012-13 onward.")
            chart = rates_chart(gdp.value.to_frame("Real GDP growth"), window or "5Y", "% year over year")
            breaks = gdp.index[gdp.base_year.ne(gdp.base_year.shift())][1:]
            for day in breaks:
                if chart.data[0].x[0] <= day <= chart.data[0].x[-1]:
                    chart.add_vline(x=day, line_dash="dash", line_color="#888888")
                    chart.add_annotation(x=day, y=1, yref="paper", text="GDP base changed", showarrow=False)
            st.plotly_chart(chart, width="stretch")
            st.caption(f"{gdp.fiscal_quarter.iloc[-1]} · {gdp.value.iloc[-1]:.1f}% YoY · "
                       f"[MoSPI quarterly levels]({gdp.source_url.iloc[-1]})")

    with st.container(border=True):
        st.subheader("Inflation")
        st.plotly_chart(inflation_chart(cpi, window or "5Y"), width="stretch")
        st.caption(CPI_CORE_NOTE)
        latest = pd.to_datetime(cpi.date.max()).strftime("%B %Y")
        st.caption(f"Monthly · Latest observation {latest} · Headline CPI and weighted core, "
                   f"year-over-year change · [MoSPI / NSO]({PORTAL})")
else:
    st.info("The first verified data release is pending.")

if cpi_path.exists() and all((cpi_path.parent / f"{name}.csv").exists() for name in ("india_10y", "repo")):
    st.header("Is monetary policy credible?")
    repo = pd.read_csv(cpi_path.parent / "repo.csv")
    yields = pd.read_csv(cpi_path.parent / "india_10y.csv", parse_dates=["date"])
    # Limit carry-forward to the final month covered by this committed release.
    policy = monthly_policy(repo, cpi, max(repo.date.max(), cpi.date.max()))
    policy.columns = ["Repo rate", "Real policy rate"]
    policy["India 10-year"] = yields.set_index("date").value
    with st.container(border=True):
        st.subheader("Policy rates and the government bond yield")
        st.caption("India · month-end · percent per annum")
        st.plotly_chart(rates_chart(policy, window or "5Y", "%"), width="stretch")
        st.caption(YIELD_NOTE)
        st.caption(f"Ten-year yield through {yields.date.max():%B %Y}. "
                   f"Real policy rate through {policy['Real policy rate'].last_valid_index():%B %Y}, "
                   f"calculated as the month-end repo rate less that month’s headline CPI inflation. "
                   f"[RBI repo history]({HANDBOOK}) · [RBI yields]({yields.source_url.iloc[-1]}) · "
                   f"[MoSPI CPI]({PORTAL})")

treasury_path = cpi_path.parent / "treasury.csv"
india_path = cpi_path.parent / "india_10y.csv"
if treasury_path.exists() and india_path.exists():
    st.header("What do markets think?")
    us = pd.read_csv(treasury_path)
    india = pd.read_csv(india_path)
    comparison = yield_comparison(india, us)
    comparison.index = pd.to_datetime(comparison.index)
    with st.container(border=True):
        st.subheader("India–US 10-year yield spread")
        st.caption("Government bond yields · month-end")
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
    st.header("Swing factor: What could knock India off course?")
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
            converted = inr_oil_price(oil, fx).to_frame()
            converted.index = pd.to_datetime(converted.index)
            st.plotly_chart(rates_chart(converted, st.session_state.get("history") or "5Y",
                                        "₹ per barrel"), width="stretch")
            st.caption(f"USD per barrel × ₹ per US dollar · Through {converted.index[-1]:%B %Y} · "
                       f"₹{converted.iloc[-1, 0]:,.2f} per barrel · [RBI FX]({fx.source_url.iloc[-1]})")
            st.caption(FX_NOTE)
