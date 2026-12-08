"""Time-series figures use one calendar window for all traces."""

import pandas as pd
import plotly.graph_objects as go

CPI_CORE_NOTE = "Core starts Jan 2015: MoSPI's vehicle-fuel indices for the 2012 basket begin Jan 2014, so the first YoY under the RBI definition is Jan 2015."


def inflation_chart(observations, window):
    frame = observations.copy()
    frame["date"] = pd.to_datetime(frame["date"])
    wide = frame.pivot(index="date", columns="series", values="value").asfreq("MS")
    end = wide.index.max()
    start = wide.index.min() if window == "Max" else max(
        wide.index.min(), end - pd.DateOffset(years={"5Y": 5, "10Y": 10}[window])
    )
    visible = wide.loc[start:end]
    chart = go.Figure()
    series = (("cpi_headline_yoy", "Headline", "#17867D"),
              ("cpi_core_yoy", "Core (computed, RBI definition)", "#C97941"))
    for key, label, color in series:
        chart.add_scatter(x=visible.index, y=visible[key], name=label, mode="lines",
                          connectgaps=False, line=dict(color=color, width=2.4),
                          hovertemplate="%{y:.2f}%<extra>%{fullData.name}</extra>")
        observed = visible[key].dropna()
        if not observed.empty:
            chart.add_scatter(x=[observed.index[-1]], y=[observed.iloc[-1]], mode="markers",
                              marker=dict(color=color, size=7), showlegend=False, hoverinfo="skip")
    change = pd.Timestamp("2026-01-01")
    if start <= change <= end:
        chart.add_vline(x=change, line_dash="dash", line_color="#888888")
        chart.add_annotation(x=change, y=1, yref="paper", text="2024 basket", showarrow=False,
                             xanchor="right", xshift=-4, yanchor="top")
    chart.add_hline(y=0, line_width=1, line_color="#888888")
    chart.update_layout(hovermode="x unified", xaxis_range=[start, end], yaxis_title="% year over year",
                        legend=dict(orientation="h", y=-0.18), margin=dict(l=5, r=10, t=18, b=10))
    return chart


def rates_chart(frame, window, units):
    end = frame.index.max()
    if window != "Max":
        frame = frame.loc[end - pd.DateOffset(years={"5Y": 5, "10Y": 10}[window]):]
    chart = go.Figure()
    for (label, values), color in zip(frame.items(), ("#17867D", "#C97941", "#637FB7")):
        chart.add_scatter(x=values.index, y=values, name=label, mode="lines",
                          connectgaps=False, line=dict(color=color, width=2.4))
        observed = values.dropna()
        if not observed.empty:
            chart.add_scatter(x=[observed.index[-1]], y=[observed.iloc[-1]], mode="markers",
                              marker=dict(color=color, size=7), showlegend=False, hoverinfo="skip")
    chart.add_hline(y=0, line_width=1, line_color="#888888")
    chart.update_layout(hovermode="x unified", yaxis_title=units,
                        legend=dict(orientation="h", y=-0.18), margin=dict(l=5, r=10, t=18, b=10))
    return chart


def oil_chart(data, window):
    data = data.set_index(pd.to_datetime(data.date)).sort_index().loc["2012-01":]
    series = data.value.to_frame(name="Indian basket")
    chart = rates_chart(series, window, "USD per barrel")
    chart.update_traces(hovertemplate="%{y:.2f} USD/bbl<extra></extra>")
    marker = pd.Timestamp("2026-03-01")
    if len(chart.data[0].x) and chart.data[0].x[0] <= marker <= chart.data[0].x[-1]:
        chart.add_vline(x=marker, line_color="#888888", line_dash="dot")
        chart.add_annotation(x=marker, y=1, yref="paper", showarrow=False, xanchor="right",
                             text="Basket mix changed")
    return chart
