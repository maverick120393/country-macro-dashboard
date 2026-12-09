"""Publication styles for the India Macro Monitor."""

import streamlit as st
import pandas as pd


def apply_theme():
    st.html("""
    <style>
    :root {--serif:"Baskerville","Iowan Old Style",Georgia,serif;}
    .stApp {--ink:var(--st-text-color,currentColor);--rule:color-mix(in srgb,currentColor 25%,transparent);
      --muted:color-mix(in srgb,currentColor 78%,transparent);--accent:var(--st-primary-color,#985019);}
    .stMainBlockContainer {max-width:1344px;padding:1.35rem clamp(1.2rem,4vw,4.2rem) 4rem;}
    header[data-testid="stHeader"] {background:transparent;height:.75rem;pointer-events:none;}
    [data-testid="stAppDeployButton"] {display:none;}
    [data-testid="stToolbar"] {position:fixed;top:.25rem;right:.35rem;left:auto;width:max-content;opacity:0;pointer-events:none;}
    [data-testid="stToolbar"]:focus-within,[data-testid="stToolbar"]:hover {opacity:1;}
    [data-testid="stToolbar"] button {pointer-events:auto;}
    .st-key-masthead {position:relative;z-index:10;}
    .st-key-masthead [data-testid="stVerticalBlock"] {gap:.15rem;}
    .st-key-masthead h1 {font:normal clamp(3.4rem,5.8vw,5.8rem)/1.03 var(--serif);
      letter-spacing:-.055em;padding:.25rem 0 .1rem;}
    .mast-rule {border-top:5px solid currentColor;padding-top:.72rem;display:flex;align-items:center;
      justify-content:space-between;font:650 .7rem/1.3 system-ui;letter-spacing:.13em;text-transform:uppercase;}
    .mast-rule .course {color:var(--muted);font-weight:500;letter-spacing:.08em;}
    .mast-meta {display:flex;align-items:flex-end;justify-content:space-between;gap:1rem;
      padding-bottom:1rem;border-bottom:1px solid var(--rule);}
    .mast-sub {font:normal clamp(1rem,1.5vw,1.35rem)/1.35 var(--serif);margin:0;}
    .dates {display:flex;gap:1.5rem;flex-shrink:0;}
    .dates small,.kpi-name,.kpi-foot,.nav-row,.chart-label {font-family:system-ui,sans-serif;}
    .dates small {display:block;font-size:.7rem;color:var(--muted);}
    .dates b {font:600 .8rem/1.4 system-ui;white-space:nowrap;}
    .kpi-grid {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:2px solid currentColor;}
    .kpi {color:inherit!important;text-decoration:none!important;display:block;min-width:0;
       border-bottom:1px solid var(--rule);padding:.7rem .85rem .75rem .25rem;}
    .kpi:not(:nth-child(4n+1)) {padding-left:.95rem;border-left:1px solid var(--rule);}
    .kpi:hover,.kpi:focus-visible {background:color-mix(in srgb,var(--accent) 8%,transparent);}
    .kpi-name {font-weight:650;display:block;font-size:.79rem;line-height:1.2;}
    .kpi-mid {display:flex;align-items:center;justify-content:space-between;gap:.2rem;}
    .kpi-value {white-space:nowrap;flex-shrink:0;font:normal clamp(1.75rem,2.6vw,2.75rem)/1.27 var(--serif);letter-spacing:-.04em;}
    .kpi-unit {font:500 .75rem system-ui;letter-spacing:0;}
    .kpi .mini-trend {display:block;min-width:0;flex-shrink:1;background-repeat:no-repeat;background-position:center;background-size:contain;width:32%;max-width:78px;height:26px;color:var(--accent);overflow:visible;}
    .kpi-foot {display:flex;gap:.45rem;justify-content:space-between;flex-wrap:wrap;color:var(--muted);font-size:.69rem;}
    .nav-row {display:flex;flex-wrap:wrap;gap:.4rem 1.3rem;align-items:center;font-size:.78rem;}
    .nav-row a {color:inherit!important;text-underline-offset:4px;}
    [class*="st-key-section_"] {border-top:3px solid currentColor;padding-top:.6rem;}
    [class*="st-key-section_"] h2 {font:normal clamp(2.1rem,3.2vw,3.1rem)/1.05 var(--serif);letter-spacing:-.04em;padding:0 0 .5rem;}
    [class*="st-key-section_"] h3 {font:normal 1.55rem/1.1 var(--serif);letter-spacing:-.02em;padding:.05rem 0;}
    [class*="st-key-section_"] [data-testid="stColumn"] {min-width:0;}
    [class*="st-key-section_"] [data-testid="stCaptionContainer"] p {line-height:1.45;font-size:.79rem;}
    .chart-label {font-size:.72rem;font-weight:600;letter-spacing:.04em;color:var(--muted);}
    .chart-val {font:normal 2.45rem/1.05 var(--serif);letter-spacing:-.04em;}
    .st-key-history [data-testid="stButtonGroup"] {margin-left:auto;}
    @media(max-width:720px) {
      .stMainBlockContainer {padding:1rem 1rem 3rem;}
      [class*="st-key-section_"] [data-testid="stHorizontalBlock"] {flex-direction:column;gap:1rem;}
      [class*="st-key-section_"] [data-testid="stColumn"] {width:100%!important;flex:1 1 auto!important;}
      .mast-rule {font-size:.62rem;letter-spacing:.09em;}
      .mast-meta {display:block;} .mast-sub {font-size:1.06rem;}
      .dates {margin-top:.85rem;gap:1.35rem;}
      .kpi-grid {grid-template-columns:repeat(2,minmax(0,1fr));}
      .kpi,.kpi:not(:nth-child(4n+1)) {padding:.65rem .55rem .65rem 0;border-left:0;}
      .kpi:nth-child(even) {border-left:1px solid var(--rule);padding-left:.7rem;}
      .kpi-foot {font-size:.65rem;gap:.15rem;} .kpi-unit {font-size:.67rem;} .kpi-value {font-size:2rem;}
      .nav-row {gap:.4rem 1rem;}
    }
    .vintage {position:relative;z-index:6;font:600 .76rem system-ui;}
    .vintage summary {cursor:pointer;text-decoration:underline;text-underline-offset:3px;}
    .vintage[open] .status-panel {display:block;right:0;top:calc(100% + 18px);}
    @media(max-width:720px) {.vintage[open] .status-panel {position:fixed;left:1rem;right:1rem;top:auto;width:auto;}}
    [class*="st-key-section_"] h2 {text-wrap:balance;}

    .dates {align-items:center;flex-wrap:wrap;gap:.6rem 1rem;}
    .run-status {position:relative;cursor:help;z-index:5;}
    .pill {display:inline-block;border:1px solid var(--rule);border-radius:1rem;padding:.28rem .6rem;
      font:600 .69rem system-ui;color:var(--ink);}
    .pill::before,.status-dot {content:"";display:inline-block;background:#54887e;border-radius:50%;
      width:6px;height:6px;margin-right:5px;vertical-align:middle;}
    .status-dot {margin:0 0 0 6px;} .status-dot.warn {background:#b76732;}
    .status-panel {display:none;position:absolute;top:100%;right:0;padding:.85rem;
      background:light-dark(#faf8f3,#142225);border:1px solid var(--rule);color:var(--ink);
      font:.77rem/1.45 system-ui;width:310px;max-height:48vh;overflow:auto;box-shadow:0 5px 16px #0002;}
    .run-status:hover .status-panel,.run-status:focus-within .status-panel {display:block;}
    .pill.partial,.pill.failed {border-color:#b77c31;}
    .pill.partial::before,.pill.failed::before {background:#b77c31;}
    .status-dot.pending {background:#87918f;}
    .tile-state,.card-state {display:block;font:500 .72rem/1.5 system-ui;}
    .pending {color:var(--muted);} .tile-state.warn,.card-state.warn {color:var(--accent);}
    .status-panel > b {display:block;white-space:normal;}
    .status-panel ul {list-style:none;padding:0;margin:.35rem 0 0;}
    .status-panel li {display:flex;justify-content:space-between;gap:.5rem;margin:0;}
    .kpi-detail {font:600 .69rem/1.4 system-ui;display:block;}
    .kpi-foot {margin-top:.17rem;}
    .nav-row a + a::before {content:"·";display:inline-block;margin-right:.8rem;color:var(--muted);}
    .nav-row {gap:.35rem .8rem;}
    [class*="st-key-section_"] {margin-top:1rem;}
    [class*="st-key-section_"] h2 {max-width:31ch;}
    .card-reading {font:normal 1.04rem/1.45 var(--serif);max-width:70ch;margin:0;}
    .card-meta {font:.72rem/1.65 system-ui;color:var(--muted);white-space:nowrap;
      max-width:100%;overflow-x:auto;scrollbar-width:thin;scrollbar-color:var(--rule) transparent;}
    .card-meta a {color:inherit!important;text-underline-offset:2px;}
    [class*="st-key-section_"] [data-testid="stExpander"] details {border:0;border-top:1px solid var(--rule);
      border-radius:0;}
    [class*="st-key-section_"] [data-testid="stExpander"] summary {padding-left:0;}
    [class*="st-key-section_"] [data-testid="stDownloadButton"] button {font-size:.8rem;border-radius:.15rem;min-height:1.8rem;}
    [class*="st-key-section_"] [data-testid="stDownloadButton"] p {font-size:.76rem;}
    @media(max-width:720px) {
      .card-meta {white-space:normal;overflow:visible;overflow-wrap:anywhere;}
      .dates {gap:.45rem;} .dates b {font-size:.74rem;}
      .status-panel {right:0;} .kpi-foot {display:grid;line-height:1.4;}
      .nav-row a + a::before {margin-right:.35rem;} .nav-row {gap:.4rem .3rem;}
    }
    </style>
    """)


def publication_chart(fig, unit):
    # Reserve at least several marker radii on a 390px-wide screen, even in Max history.
    if fig.layout.xaxis.range:
        start, end = map(pd.Timestamp, fig.layout.xaxis.range)
        pad = (end - start) * .045
        fig.update_xaxes(range=[start - pad, end + pad])
    right = fig.layout.margin.r or 10
    fig.update_layout(height=286, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(t=43, b=25, l=0, r=right), yaxis_title=unit, hovermode="closest",
                      showlegend=False, font_family="Arial, sans-serif")
    fig.update_yaxes(showgrid=True, griddash="dot", gridcolor="rgba(117,124,119,.35)", zeroline=True,
                     zerolinecolor="rgba(117,124,119,.45)", title_font_size=11, tickfont_size=11, automargin=True)
    fig.update_xaxes(showgrid=False, tickfont_size=11, nticks=4, tickformat="%Y", automargin=True)
    return fig
