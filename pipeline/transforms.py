"""Calendar alignment for monthly financial indicators."""

import pandas as pd


def monthly_policy(repo, cpi, as_of):
    """Rate in force at each completed month-end, joined to that month's headline CPI."""
    events = repo.set_index(pd.to_datetime(repo.date)).value.sort_index()
    inflation = cpi[cpi.series.eq("cpi_headline_yoy")].copy()
    inflation.index = pd.to_datetime(inflation.date) + pd.offsets.MonthEnd(0)
    calendar = pd.date_range(inflation.index.min(), pd.Timestamp(as_of).normalize(), freq="ME")
    nominal = events.reindex(calendar, method="ffill")
    return pd.DataFrame({"repo": nominal, "real_policy": nominal - inflation.value.reindex(calendar)})


def monthly_treasury(daily, as_of):
    """Keep the last nonmissing nominal ten-year observation within each closed month."""
    data = daily.dropna(subset=["value"]).copy()
    data["observed_on"] = pd.to_datetime(data["date"])
    data["month_end"] = data.observed_on + pd.offsets.MonthEnd(0)
    return (data.loc[data.month_end <= pd.Timestamp(as_of).normalize()]
            .sort_values("observed_on").drop_duplicates("month_end", keep="last").set_index("month_end"))


def inr_oil_price(oil, fx):
    """USD/barrel times INR/USD for the same observation month."""
    left = oil.set_index("date").value
    right = fx.set_index("date").value
    return left.mul(right).dropna().rename("INR per barrel")


def yield_comparison(india, us):
    yields = pd.concat([india.set_index("date").value.rename("india"),
                        us.set_index("date").value.rename("us")], axis=1, join="inner")
    return pd.DataFrame({"spread": yields.india - yields.us,
                         "ratio": (1 + yields.india / 100) / (1 + yields.us / 100)})
