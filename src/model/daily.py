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


def brent_daily(full: bool = False) -> pd.DataFrame:
    """Log returns between 00:00 UTC points. Hours read as a change of contract month get WTI's move instead."""
    s = oil_steps(points="24h", full=full)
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


def features(eligible_only: bool = True) -> tuple[pd.DataFrame, dict]:
    """Information known at each 00:00 UTC point, and the names of the columns in each group."""
    b = brent_daily(full=True).ret_adj * 100
    f = pd.DataFrame({"brent_1": b, "brent_5": b.rolling(5).sum(), "brent_20": b.rolling(20).sum(), "brent_vol": b.rolling(20).std()})
    base = daily(eligible_only)
    base = base[:base.index[base.pol.notna() & base.pw.notna()][-1]]
    idx = base.index
    c = closes().ffill()
    day = pd.DatetimeIndex([t.tz_localize(None).normalize() - pd.Timedelta(days=1) for t in idx])
    lev = np.log(c[["^OVX", "^VIX"]]).reindex(c.index.union(day)).ffill().loc[day]
    lev.index = idx
    x = market_panel(idx)
    o = odds_index(panel(eligible_only))[["pol", "pw"]]
    o = o.reindex(o.index.union(idx))
    o = o[o.index.isin(b.index) | o.index.isin(idx)].ffill()
    odds = pd.concat([o.add_suffix("_level"), o.diff().add_suffix("_d1"), o.diff(5).add_suffix("_d5")], axis=1).loc[idx]
    out = pd.concat([f.loc[idx], lev.add_prefix("level_"), x, odds], axis=1)
    groups = {"brent": list(f), "OVX and VIX level": ["level_^OVX", "level_^VIX"]}
    for s, (g, _) in PANEL.items():
        groups.setdefault(g, []).append(s)
    groups["political odds"] = [k for k in odds if k.startswith("pol")]
    groups["PortWatch odds"] = [k for k in odds if k.startswith("pw")]
    return out, groups


def targets(idx: pd.DatetimeIndex) -> pd.DataFrame:
    """Brent over the next 1 and 5 trading days, and the absolute next-day move. Nothing after 26 November 00:00."""
    b = brent_daily(full=True).ret_adj * 100
    b = b[b.index <= S1]
    y = pd.DataFrame({"r1": b.shift(-1), "r5": b.rolling(5).sum().shift(-5), "abs1": b.shift(-1).abs()})
    return y.loc[idx]
