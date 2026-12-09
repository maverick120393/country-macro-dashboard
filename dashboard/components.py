"""Publication header, release status, KPI strip and shared card elements."""

from base64 import b64encode
from html import escape
from dataclasses import dataclass

from pipeline.validate import is_overdue
import json

import pandas as pd
import streamlit as st


def number(value, precision=2, signed=False):
    return format(value, f"{'+' if signed else ''},.{precision}f").replace("-", "−")


@dataclass(frozen=True)
class SeriesState:
    stale: bool
    retry_pending: bool

    @property
    def label(self):
        flags = []
        if self.stale:
            flags.append("Stale")
        if self.retry_pending:
            flags.append("Retry pending")
        return " · ".join(flags) or "Current"

    @property
    def style(self):
        return "warn" if self.stale else "pending" if self.retry_pending else "current"


def release_status(metadata, log_path, as_of=None):
    runs = [json.loads(line) for line in log_path.read_text().splitlines() if line.strip()] if log_path.exists() else []
    accepted = [pd.Timestamp(r["finished_at_utc"]) for r in runs if r["status"] in {"success", "partial"}]
    published = [pd.Timestamp(v["published_at_utc"]) for v in metadata.values() if v.get("published_at_utc")]
    stamp = max(accepted or published, default=None)
    run = runs[-1] if runs else {}
    today = as_of or pd.Timestamp.now(tz="UTC")
    states = {}
    for key, info in metadata.items():
        item = run.get("series", {}).get(key, {})
        overdue = is_overdue(info["frequency"], info["validation"]["freshness_anchor"], today)
        pending = bool(item.get("retry_pending", item.get("error")) or info.get("retained_error"))
        states[key] = SeriesState(overdue, pending)
    return stamp, run, states


def pill_tone(status, states):
    return "amber" if status == "failed" or any(state.stale for state in states.values()) else "green"


def masthead(metadata, directory):
    stamp, run, states = release_status(metadata, directory / "refresh_log.jsonl")
    time_label = "Awaiting publication"
    if stamp is not None:
        india, central = stamp.tz_convert("Asia/Kolkata"), stamp.tz_convert("America/Chicago")
        central_fmt = "%H:%M CT" if india.date() == central.date() else "%-d %b %Y, %H:%M CT"
        time_label = f"{india:%-d %b %Y, %H:%M IST} · {central.strftime(central_fmt)}"
    status = run.get("status", "unlogged")
    current = sum(state.style == "current" for state in states.values())
    word = {"failed": "Failed", "unlogged": "Awaiting run"}.get(status, "Updated")
    label = f"{word} · {current}/{len(states)} current"
    pending = sum(state.retry_pending for state in states.values())
    if pending:
        label += f" · {pending} retry pending"
    rows = "".join(f'<li><span>{escape(key.replace("_"," "))}</span><b class="{state.style}">{state.label}</b></li>'
                   for key, state in states.items())
    vintages = "".join(f'<li><span>{escape(k.replace("_", " "))}</span><span><b>{escape(v.get("latest_actual_fy", v["latest_obs"]))}</b>'
                       f'<small class="{states[k].style}">{states[k].label}</small></span></li>' for k, v in metadata.items())
    with st.container(key="masthead"):
        st.html('<div class="mast-rule"><span>International Finance</span>'
                '<span class="course">Kellogg · FINC-470</span></div>')
        st.title("India Macro Monitor")
        st.html(f'<div class="mast-meta"><p class="mast-sub">Eight indicators, five questions · primary sources · refreshed daily</p><div class="dates"><div>'
                f'<small>Last successful refresh</small><b>{time_label}</b></div>'
                f'<details class="vintage"><summary>Data vintage</summary><div class="status-panel"><b>Latest observation · fiscal series show latest actual</b><ul>{vintages}</ul></div></details>'
                f'<div class="run-status" tabindex="0" aria-label="Per-series release status">'
                f'<span class="pill {status} {pill_tone(status, states)}" data-run="{escape(run.get("run_id", ""))}">{escape(label)}</span>'
                f'<div class="status-panel"><b>Series status</b><ul>{rows}</ul></div></div></div></div>')
    return states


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


def indicator_strip(data, states):
    specs = (
        ("gdp", "gdp_yoy", "Real GDP growth", "%", "pp", "health", 1, "prior qtr"),
        ("cpi", "cpi_headline_yoy", "Headline inflation", "%", "pp", "health", 2, "prior month"),
        ("repo", "rbi_repo", "Policy repo rate", "%", "pp", "policy", 2, "prior decision"),
        ("derived", "rer", "Real exchange rate", "%", "pts", "external", 1, "prior month"),
        ("trade", "trade_balance_12m", "Goods balance · 12m avg", "$bn", "$bn", "external", 2, "prior month"),
        ("weo", "govt_debt", "Government debt", "% GDP", "pp", "fiscal", 1, "prior FY"),
        ("derived", "yield_spread", "India–US 10Y spread", "pp", "pp", "markets", 2, "prior month"),
        ("oil", "indian_basket_usd", "Indian basket crude", "$/bbl", "$/bbl", "oil", 2, "prior month"),
    )
    tiles = []
    for file, key, label, unit, delta_unit, anchor, precision, comparison in specs:
        rows = data[file].loc[data[file].series.eq(key)]
        if "status" in rows:
            rows = rows.loc[rows.status.eq("actual")]
        latest = rows.iloc[-1]
        day = latest.date
        period = latest.get("fiscal_quarter", latest.get("fiscal_year", day.strftime("%b %Y")))
        if latest.frequency == "event":
            period = day.strftime("%d %b %Y")
        previous = rows.iloc[-2]
        change = number(latest.value - previous.value, precision, signed=True)
        delta = f"{change} {delta_unit} vs {comparison}"
        if latest.frequency == "monthly" and day.to_period("M") - 1 != previous.date.to_period("M"):
            delta = "Prior month unavailable"
        value = number(latest.value, precision)
        detail = ""
        if key == "rer":
            value = number(latest.value - 100, 1, signed=True)
            detail = f'<span class="kpi-detail">vs {rows.date.iloc[0]:%Y}–{day:%y} avg · {latest.value:.1f} index</span>'
        state = states[key]
        note = f'<span class="tile-state {state.style}">{state.label}</span>' if state.style != "current" else ""
        tiles.append(f'<a class="kpi" href="#{anchor}"><span class="kpi-name">{label}'
                     f'<i class="status-dot {state.style}" title="{state.label}" aria-label="{state.label}"></i></span>'
                     f'<span class="kpi-mid"><span class="kpi-value">{value}<span class="kpi-unit"> {unit}</span>'
                     f'</span>{sparkline(rows)}</span>{detail}{note}<span class="kpi-foot"><span>{delta}</span>'
                     f'<span>{escape(period)}</span></span></a>')
    st.html('<div class="kpi-grid">' + ''.join(tiles) + '</div>')
    nav = (("health", "Economy healthy?"), ("policy", "Policy credible?"), ("external", "Paying its way?"),
           ("fiscal", "Government solvent?"), ("markets", "Markets"), ("oil", "Oil"))
    st.html('<nav class="nav-row" aria-label="Economic questions">' +
            ''.join(f'<a href="#{anchor}">{name}</a>' for anchor, name in nav) + '</nav>')


def card_title(title, value, context):
    st.subheader(title)
    st.html(f'<div class="chart-val">{escape(value)}</div><div class="chart-label">{escape(context)}</div>')


def card_footer(key, units, frequency, sources, latest, transform, notes, data, reading, *, states):
    links = " / ".join(f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(name)}</a>'
                       for name, url in sources)
    fields = [escape(units), escape(frequency), links, escape(latest), escape(transform)]
    st.html(f'<p class="card-reading">{escape(reading["output"])}</p>')
    st.html('<div class="card-meta" tabindex="0" aria-label="Chart metadata">' + ' · '.join(fields) + '</div>')
    for series in data.series.unique():
        state = states[series]
        if state.stale:
            st.html(f'<small class="card-state warn">Stale · {escape(series.replace("_", " "))} exceeds its publication lag.</small>')
        if state.retry_pending:
            st.html(f'<small class="card-state pending">Retry pending · {escape(series.replace("_", " "))} · last value retained.</small>')
    with st.expander("How to read this"):
        for note in notes:
            st.markdown(note)
        st.caption("Reading rule · " + reading["rule"])
    st.download_button("Download CSV", data=data.to_csv(index=False, date_format="%Y-%m-%d").encode("utf-8-sig"),
                       mime="text/csv", file_name=f"india-{key}.csv", key=f"csv-{key}", on_click="ignore")


def evidence_sections(directory):
    from urllib.parse import urljoin
    import re

    repo = "https://github.com/maverick120393/country-macro-dashboard"
    docs = directory.parent / "docs"
    for title, filename in (("Methodology & sources", "METHODOLOGY.md"), ("Refresh log", None),
                            ("Verification", "verification.md")):
        with st.expander(title):
            if filename:
                report = (docs / filename).read_text().partition("\n")[2]
                report = re.sub(r"\]\((\.{1,2}/[^)]+)\)", lambda m: "](" + urljoin(repo + "/blob/main/docs/", m[1]) + ")", report)
                st.markdown(report)
            else:
                path = directory / "refresh_log.jsonl"
                lines = path.read_text().splitlines() if path.exists() else []
                records = []
                for line in lines[-30:][::-1]:
                    run = json.loads(line)
                    stamp = pd.Timestamp(run["finished_at_utc"])
                    updated = [k for k, v in run["series"].items() if v["changed"]]
                    records.append({"IST": stamp.tz_convert("Asia/Kolkata").strftime("%d %b %Y %H:%M"),
                                    "US Central": stamp.tz_convert("America/Chicago").strftime("%d %b %Y %H:%M"),
                                    "Status": run["status"],
                                    "Retry pending": ", ".join(k for k,v in run["series"].items() if v.get("retry_pending", v.get("error"))) or "None",
                                    "Stale": ", ".join(k for k,v in run["series"].items() if v.get("stale")) or "None",
                                    "Series updated": ", ".join(updated) or "None"})
                if records:
                    st.dataframe(pd.DataFrame(records), hide_index=True)
                else:
                    st.caption("No automated runs have been recorded yet.")
    st.divider()
    st.caption(f"Data are subject to publisher revisions. For educational use. · [GitHub repository]({repo}) · Kellogg FINC-470")
