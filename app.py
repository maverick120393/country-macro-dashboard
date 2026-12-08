"""Streamlit entry point for the Kellogg FINC-470 India Macro Monitor."""

from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard.charts import CPI_CORE_NOTE, inflation_chart
from pipeline.sources.mospi import PORTAL

st.set_page_config(page_title="India Macro Monitor", layout="wide")
st.title("India Macro Monitor")
st.caption("Kellogg FINC-470 · International Finance")
cpi_path = Path(__file__).parent / "data/processed/cpi.csv"
if cpi_path.exists():
    window = st.segmented_control("History", ["5Y", "10Y", "Max"], default="5Y",
                                  selection_mode="single", key="history")
    cpi = pd.read_csv(cpi_path)
    st.header("Is the economy healthy?")
    with st.container(border=True):
        st.subheader("Inflation")
        st.plotly_chart(inflation_chart(cpi, window or "5Y"), width="stretch")
        st.caption(CPI_CORE_NOTE)
        latest = pd.to_datetime(cpi.date.max()).strftime("%B %Y")
        st.caption(f"Monthly · Latest observation {latest} · Headline CPI and weighted core, "
                   f"year-over-year change · [MoSPI / NSO]({PORTAL})")
else:
    st.info("The first verified data release is pending.")
