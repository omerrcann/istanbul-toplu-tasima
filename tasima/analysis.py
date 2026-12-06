"""Analyses that need more than SQL: the weather regression."""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from .db import query

FORMULA = (
    "np.log(passages) ~ rainy + np.log1p(precip) + wind + temp"
    " + C(weekday) + ramadan + t"
)
TERMS = {
    "rainy[T.True]": ("Yağışlı gün (≥1 mm)", "yağışsız güne göre"),
    "np.log1p(precip)": ("Yağış miktarı", "yağış 2 katına çıkınca"),
    "wind": ("Rüzgâr hızı", "+10 km/s"),
    "temp": ("Sıcaklık", "+5 °C"),
    "ramadan[T.True]": ("Ramazan", "diğer günlere göre"),
}
SCALE = {"wind": 10.0, "temp": 5.0, "np.log1p(precip)": np.log(2)}


def daily_weather(con) -> pd.DataFrame:
    return con.execute(
        """SELECT date, sum(precipitation) AS precip,
                  avg(wind_speed_10m) FILTER (WHERE hour BETWEEN 6 AND 22) AS wind,
                  max(wind_gusts_10m) AS gust,
                  avg(temperature_2m) FILTER (WHERE hour BETWEEN 6 AND 22) AS temp
           FROM weather GROUP BY date ORDER BY date"""
    ).fetchdf()


def model_frame(con, mode: str | None = None) -> pd.DataFrame:
    daily = query(con, "daily_totals")
    if mode:
        daily = daily[daily["mode"] == mode]
    cols = ["date", "weekday", "is_weekend", "normal", "school_open", "ramadan"]
    d = daily.groupby(cols, as_index=False)["passages"].sum()
    d = d.merge(daily_weather(con), on="date")
    d = d[d["normal"]].copy()
    d["rainy"] = d["precip"] >= 1.0
    d["t"] = (d["date"] - d["date"].min()).dt.days / 7.0  # weeks, captures slow seasonal drift
    return d


def weather_effect(con, mode: str | None = None):
    """OLS on log daily passages (normal days only).

    Weekday, school and Ramadan dummies plus a linear trend remove the calendar
    so the weather terms are compared like for like. Standard errors are HAC
    (Newey-West, 7 lags) because consecutive days are correlated.
    """
    d = model_frame(con, mode)
    m = smf.ols(FORMULA, data=d).fit(cov_type="HAC", cov_kwds={"maxlags": 7})
    rows = []
    for term, (label, unit) in TERMS.items():
        if term not in m.params:
            continue
        k = SCALE.get(term, 1.0)
        b, se = m.params[term] * k, m.bse[term] * k
        pct = lambda v: (np.exp(v) - 1) * 100  # noqa: E731
        rows.append({"term": label, "change": unit, "effect_pct": pct(b), "lower_pct": pct(b - 1.96 * se), "upper_pct": pct(b + 1.96 * se), "p_value": m.pvalues[term]})
    return m, pd.DataFrame(rows).round(3), d
