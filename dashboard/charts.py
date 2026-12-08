"""Publication charts. Period filters change the view, never the comparison basis."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

CPI_CORE_NOTE = "Core starts Jan 2015: MoSPI's vehicle-fuel indices for the 2012 basket begin Jan 2014, so the first YoY under the RBI definition is Jan 2015."
RULE = "rgba(120,130,128,.78)"


def palette():
    if st.context.theme.type == "dark":
        return ("#62C6BC", "#E4A374", "#A1B8E2")
    return ("#146C65", "#985019", "#416696")


def visible(frame, window):
    if window == "Max":
        return frame
    return frame.loc[frame.index[-1] - pd.DateOffset(years={"5Y": 5, "10Y": 10}[window]):]


def dated_marker(fig, day, label, y=1.02, anchor="right"):
    start, end = fig.data[0].x[0], fig.data[0].x[-1]
    day = pd.Timestamp(day)
    if start <= day <= end:
        fig.add_vline(x=day, line_width=1, line_dash="dash", line_color=RULE)
        fig.add_annotation(x=day, y=y, yref="paper", text=label, xanchor=anchor,
                           yanchor="bottom", showarrow=False, font_size=10)


def rates_chart(frame, window, units):
    frame = visible(frame, window)
    fig = go.Figure()
    ends = []
    for (name, values), color in zip(frame.items(), palette(), strict=False):
        fig.add_scatter(x=values.index, y=values, name=name, mode="lines", connectgaps=False,
                        line=dict(color=color, width=2.4), hovertemplate="%{y:,.2f}<extra>%{fullData.name}</extra>")
        points = values.dropna()
        if not points.empty:
            value = points.iloc[-1]
            fig.add_scatter(x=points.index[-1:], y=[value], mode="markers", showlegend=False,
                            marker=dict(color=color, size=6), hoverinfo="skip")
            ends.append((value, name, color))
    # Reserve a right gutter. Separate close endpoints in data space to keep text readable.
    if len(ends) > 1:
        spacing = (frame.max().max() - frame.min().min() or 1) * .085
        previous = float("-inf")
        for value, name, color in sorted(ends):
            position = max(value, previous + spacing)
            short = {"Core (computed, RBI definition)": "Core"}.get(name, name)
            fig.add_annotation(x=1, xref="paper", y=position, xanchor="left", xshift=5,
                               text=short, font=dict(size=11, color=color), showarrow=False)
            previous = position
    fig.update_layout(showlegend=False, yaxis_title=units, margin_r=65 if len(ends) > 1 else 9)
    fig.update_xaxes(range=[frame.index[0], frame.index[-1]])
    return fig


def inflation_chart(observations, window):
    frame = observations.assign(date=pd.to_datetime(observations.date))
    frame = frame.pivot(index="date", columns="series", values="value").asfreq("MS")
    frame = frame[["cpi_headline_yoy", "cpi_core_yoy"]]
    frame.columns = ["Headline", "Core (computed, RBI definition)"]
    chart = rates_chart(frame, window, "% YoY")
    chart.add_hrect(y0=2, y1=6, fillcolor="rgba(62,151,124,.13)", line_width=0, layer="below")
    chart.add_hline(y=4, line_color=RULE, line_width=1, line_dash="dot")
    chart.add_annotation(x=0, xref="paper", y=4, text="RBI target 4% (2–6%)", xanchor="left",
                         yanchor="bottom", font_size=10, showarrow=False)
    dated_marker(chart, "2026-01-01", "2024 basket")
    return chart


def gdp_average(rows):
    base = rows.loc[rows.date.ge(pd.Timestamp("2012-04-01"))]
    covid_years = base.date.between("2020-04-01", "2022-03-31")
    return base.loc[~covid_years, "value"].mean()


def gdp_chart(rows, window):
    values = visible(rows.set_index("date"), window)
    avg = gdp_average(rows)
    positive, negative, _ = palette()
    colors = [negative if value < 0 else positive for value in values.value]
    fig = go.Figure(go.Bar(x=values.index, y=values.value, customdata=values.fiscal_quarter,
                           marker=dict(color=colors, opacity=[.72] * (len(values)-1) + [1]),
                           hovertemplate="%{customdata} · %{y:.1f}%<extra></extra>"))
    fig.add_hline(y=avg, line_dash="dot", line_color=RULE, line_width=1.5)
    fig.add_annotation(x=1, xref="paper", y=avg, text=f"Avg {avg:.1f}%", xanchor="left",
                       showarrow=False, font_size=10)
    start = max(values.index[0], pd.Timestamp("2020-04-01"))
    end = min(values.index[-1], pd.Timestamp("2023-04-01"))
    if start < end:
        fig.add_vrect(x0=start, x1=end, line_width=0, fillcolor="rgba(129,138,135,.09)", layer="below")
        fig.add_annotation(x=start + (end-start)/2, y=1.13, yref="paper", text="COVID base effects",
                           showarrow=False, font_size=10, yanchor="bottom")
    changes = rows.date[rows.base_year.ne(rows.base_year.shift())].iloc[1:]
    for day in changes:
        dated_marker(fig, day, "GDP base changed", 1.0, "left")
    fig.update_layout(showlegend=False, margin_r=54, bargap=.23)
    return fig


def fiscal_chart(rows, window):
    actual = rows.loc[rows.status.eq("actual")].set_index("date")
    forecast = rows.loc[rows.status.ne("actual")].set_index("date")
    past = visible(actual, window)
    fig = rates_chart(past.value.to_frame("Actual"), "Max", "% of GDP")
    if not forecast.empty:
        future = pd.concat([actual.tail(1), forecast])
        fig.add_scatter(x=future.index, y=future.value, name="Estimate / projection",
                        mode="lines", line=dict(color=palette()[1], dash="dash", width=2))
        fig.add_scatter(x=forecast.index[-1:], y=forecast.value.tail(1), mode="markers",
                        marker=dict(size=6, color=palette()[1]), hoverinfo="skip")
        fig.add_vline(x=forecast.index[0], line_width=1, line_dash="dot", line_color=RULE)
        fig.add_annotation(x=actual.index[-1], y=actual.value.iloc[-1], text="Actual",
                           showarrow=False, yshift=12, xanchor="right", font_size=10)
        fig.add_annotation(x=forecast.index[-1], y=forecast.value.iloc[-1], text="Projection",
                           showarrow=False, xanchor="left", font_size=10)
        fig.update_layout(margin_r=63)
    dates = rows.loc[rows.date >= past.index[0]]
    ticks = dates.iloc[::max(1, (len(dates)+3)//4)]
    fig.update_xaxes(range=[past.index[0], dates.date.iloc[-1]], tickmode="array", tickvals=ticks.date,
                     ticktext=ticks.fiscal_year.str.replace("FY", "FY ", regex=False))
    return fig


def oil_chart(data, window):
    dates = data.set_index(pd.to_datetime(data.date)).sort_index().loc["2012-01":]
    fig = rates_chart(dates.value.to_frame("Indian basket"), window, dates.units.iloc[-1])
    dated_marker(fig, "2022-02-01", "Russia–Ukraine", anchor="left")
    dated_marker(fig, "2026-03-01", "Basket mix changed", y=1.12)
    return fig
