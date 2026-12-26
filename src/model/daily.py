"""Daily data for the FAVAR and the forecasts: odds indices, Brent returns and the market panel.

A day ends at 00:00 UTC on a weekday, the same points as in the main test. Point t uses the last session before it,
so a value stamped t is known at t.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.fetch.daily_panel import PANEL, closes
from src.gate.coverage import S0, S1, panel
from src.model.steps import oil_steps

HORIZON = 60   # days of the constant-maturity probability


def odds_index(p: pd.DataFrame) -> pd.DataFrame:
    """Average hazard per arm, as the log-odds of the event within 60 days. No volume weights."""
    u = p[p.usable & (p.t.dt.hour == 0) & (p.t.dt.day_of_week < 5)].copy()
    u["hazard"] = -np.log(1 - u.price) / u.days
    h = u.groupby(["t", "arm"]).hazard.agg(["mean", "size"]).unstack("arm")
    q = 1 - np.exp(-HORIZON * h["mean"])
    out = np.log(q / (1 - q)).rename(columns={"political": "pol", "portwatch": "pw"})
    return out.join(h["size"].rename(columns={"political": "n_pol", "portwatch": "n_pw"}))


def brent_daily() -> pd.DataFrame:
    """Log returns between 00:00 UTC points. Hours read as a change of contract month get WTI's move instead."""
    s = oil_steps(points="24h")
    return s.set_index("t1")[["t0", "ret", "ret_adj", "roll", "switch"]]


def market_panel(index: pd.DatetimeIndex) -> pd.DataFrame:
    """Each series at its last close dated before the day that starts at point t, transformed over the points."""
    c = closes().ffill()
    index, want = index.insert(0, index[0] - pd.offsets.BusinessDay(1)), index
    day = pd.DatetimeIndex([t.tz_localize(None).normalize() - pd.Timedelta(days=1) for t in index])
    x = c.reindex(c.index.union(day)).ffill().loc[day]
    x.index = index
    out = {}
    for s, (_, how) in PANEL.items():
        out[s] = np.log(x[s]).diff() * 100 if how == "dlog" else x[s].diff()
    return pd.DataFrame(out).loc[want]


def daily(eligible_only: bool = True) -> pd.DataFrame:
    """One row per 00:00 UTC point with a Brent price: odds indices, Brent return in per cent, coverage flags."""
    b = brent_daily()
    d = odds_index(panel(eligible_only)).reindex(b.index).join(b)
    d = d[(d.index >= S0) & (d.index <= S1)]
    d["brent"] = d.ret_adj * 100
    return d
