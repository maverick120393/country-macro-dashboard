"""Header, section navigation, and observations used in the eight KPI tiles."""

from base64 import b64encode
from html import escape

import pandas as pd
import streamlit as st


def masthead(metadata, data_dir):
    refresh = pd.Timestamp(metadata["rer"]["published_at_utc"])
    actual = []
    for path in data_dir.glob("*.csv"):
        frame = pd.read_csv(path)
        if "status" in frame:
            frame = frame.loc[frame.status.eq("actual")]
        actual.append(frame.date.max())
    latest = pd.Timestamp(max(actual))
    with st.container(key="masthead"):
        st.html('<div class="mast-rule"><span>International Finance</span>'
                '<span class="course">Kellogg · FINC-470</span></div>')
        st.title("India Macro Monitor")
        st.html(f'<div class="mast-meta"><p class="mast-sub">Eight indicators, five questions · primary sources</p>'
                f'<div class="dates"><div><small>Last successful refresh</small><b>{refresh:%d %b %Y · %H:%M UTC}</b></div>'
                f'<div><small>Latest observation</small><b>{latest:%d %b %Y}</b></div></div></div>')


def sparkline(frame):
    """Preserve calendar gaps in the small charts as well as the full-size plots."""
    points = frame.tail(18).copy()
    dates = pd.to_datetime(points.date)
    values = points.value
    width = max(1, (dates.iloc[-1] - dates.iloc[0]).days)
    span = values.max() - values.min()
    x = 1 + 74 * (dates - dates.iloc[0]).dt.days / width
    y = 13 - 20 * (values - (values.max() + values.min()) / 2) / (span or 1)
    previous = None
    parts = []
    for day, px, py in zip(dates, x, y):
        gap = previous is None or (points.frequency.iloc[0] == "monthly" and
                                   day.to_period("M").ordinal - previous.to_period("M").ordinal > 1)
        parts.append(f'{"M" if gap else "L"}{px:.1f},{py:.1f}')
        previous = day
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 78 26" color="#ae633e"><path d="{" ".join(parts)}" fill="none" '
            f'stroke="currentColor" stroke-width="1.6"/><circle cx="{x.iloc[-1]:.1f}" cy="{y.iloc[-1]:.1f}" '
            'r="2.3" fill="currentColor"/></svg>')
    encoded = b64encode(svg.encode()).decode("ascii")
    return (f'<span class="mini-trend" aria-hidden="true" style="background-image:'
            f'url(data:image/svg+xml;base64,{encoded})"></span>')


def indicator_strip(data_dir):
    specs = (
        ("gdp", "gdp_yoy", "Real GDP growth", "%", "pp", "health"),
        ("cpi", "cpi_headline_yoy", "Headline inflation", "%", "pp", "health"),
        ("repo", "rbi_repo", "Policy repo rate", "%", "pp", "policy"),
        ("derived", "rer", "Real exchange rate", "index", "pts", "external"),
        ("trade", "trade_balance_12m", "Goods balance · 12m avg", "$bn", "$bn", "external"),
        ("weo", "govt_debt", "Government debt", "% GDP", "pp", "fiscal"),
        ("derived", "yield_spread", "India–US 10Y spread", "pp", "pp", "markets"),
        ("oil", "indian_basket_usd", "Indian basket crude", "$/bbl", "$/bbl", "oil"),
    )
    tiles = []
    for file, key, label, unit, delta_unit, anchor in specs:
        dataset = pd.read_csv(data_dir / f"{file}.csv")
        rows = dataset.loc[dataset.series.eq(key)]
        if "status" in rows:
            rows = rows.loc[rows.status.eq("actual")]
        latest = rows.iloc[-1]
        day = pd.Timestamp(latest.date)
        period = latest.get("fiscal_quarter", latest.get("fiscal_year", day.strftime("%b %Y")))
        if latest.frequency == "event":
            period = day.strftime("%d %b %Y")
        change = latest.value - rows.iloc[-2].value
        tiles.append(f'<a class="kpi" href="#{anchor}"><span class="kpi-name">{escape(label)}</span>'
                     f'<span class="kpi-mid"><span class="kpi-value">{latest.value:.2f}'
                     f'<span class="kpi-unit"> {unit}</span></span>{sparkline(rows)}</span>'
                     f'<span class="kpi-foot"><span>Δ {change:+.2f} {delta_unit}</span>'
                     f'<span>{escape(period)}</span></span></a>')
    st.html('<div class="kpi-grid">' + ''.join(tiles) + '</div>')
    st.html('<nav class="nav-row" aria-label="Economic questions">' + ''.join(
        f'<a href="#{anchor}">{name}</a>' for anchor, name in (
            ("health", "Economic health"), ("policy", "Monetary policy"), ("external", "External balance"),
            ("fiscal", "Fiscal position"), ("markets", "Markets"))) + '</nav>')
