"""12-hour steps: volatility-scaled Brent returns and the contract panel.

`oil_steps` and `odds_panel` are separate on purpose. Before the freeze only the power simulation joined them, with shuffled returns.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.gate.coverage import BREAK, S0, S1, bars

# Last trading day of ICE Brent futures: last business day (England and Wales) of the second month before delivery.
ICE_EXPIRY = ["2026-02-27", "2026-03-31", "2026-04-30", "2026-05-29", "2026-06-30", "2026-07-31", "2026-08-28",
              "2026-09-30", "2026-10-30", "2026-11-30"]


# Last trading day of NYMEX WTI futures: three business days before the 25th of the month before delivery.
NYMEX_EXPIRY = ["2026-02-20", "2026-03-20", "2026-04-21", "2026-05-19", "2026-06-22", "2026-07-21", "2026-08-20",
                "2026-09-22", "2026-10-20", "2026-11-20"]
SWITCH = 0.02   # an hourly move this large that the other crude does not share is read as a change of contract month


def contract_switches(symbol: str = "BZ_F", other: str = "CL_F", size: float = SWITCH) -> pd.Series:
    """Hours in which Yahoo's continuous series jumps to another contract month, with the excess move.

    A bar is flagged when the series moves by more than `size` and by more than `size` relative to the other crude,
    in the same direction. Uses oil prices only.
    """
    x = pd.DataFrame({"a": np.log(bars(symbol)), "b": np.log(bars(other))})
    x["b"] = x.b.ffill()
    d = x.dropna().diff()
    gap = d.a - d.b
    return gap[(d.a.abs() > size) & (gap.abs() > size) & (np.sign(gap) == np.sign(d.a))]


def oil_steps(symbol: str = "BZ_F", decay: float = 0.94, points: str = "12h", switches: str = "drop",
              full: bool = False) -> pd.DataFrame:
    """Steps between successive points with a price. Closed periods are merged into the next open step.

    Steps around an expiry have no return. Steps that start and end on different contract months have none either
    with switches="drop", keep it with "keep", and get the other crude's move in the flagged hours with "adjust".
    """
    b = bars(symbol)
    grid = pd.date_range(pd.Timestamp("2026-02-03", tz="UTC"), S1, freq=points)
    p = b.reindex(grid).dropna()
    s = pd.DataFrame({"t0": p.index[:-1], "t1": p.index[1:], "ret": np.diff(np.log(p.values))})
    j = contract_switches(symbol, "CL_F" if symbol == "BZ_F" else "BZ_F")
    net = np.array([j[(j.index > a) & (j.index <= e)].sum() for a, e in zip(s.t0, s.t1)])
    s["switch"] = np.abs(net) > SWITCH
    s["ret_adj"] = s.ret - net     # the flagged hours get the other crude's move
    roll = np.zeros(len(s), bool)
    for d in ICE_EXPIRY if symbol == "BZ_F" else NYMEX_EXPIRY:
        close = pd.Timestamp(d, tz="UTC") + pd.Timedelta(hours=19, minutes=30)   # as registered; settlement is 19:30 in London, 18:30 UTC in summer, which marks the same steps
        nxt = close + pd.Timedelta(hours=24)
        roll |= ((s.t0 < nxt) & (s.t1 > close)).to_numpy()
    s["roll"] = roll
    base = s.ret_adj if switches == "adjust" else s.ret
    r = base.where(~(s.roll | (s.switch & (switches == "drop"))))
    v = np.full(len(s), np.nan)
    var = np.nanvar(r[:20])
    for i in range(len(s)):
        v[i] = np.sqrt(var)
        if np.isfinite(r.iloc[i]):
            var = decay * var + (1 - decay) * r.iloc[i] ** 2
    s["vol"] = v
    s["r"] = r / v
    return s if full else s[(s.t0 >= S0) & (s.t1 <= S1)].reset_index(drop=True)


def odds_panel(p: pd.DataFrame, windows: pd.DataFrame, volume: dict, both_ends: bool = True, late_from=BREAK) -> pd.DataFrame:
    """One row per contract and step window (t0, t1) with a usable price. Uses only the timing of `windows`."""
    a = p[["id", "arm", "family", "t", "price", "days", "usable"]].rename(columns={"t": "t0"})
    e = p[["id", "t", "price", "usable"]].rename(columns={"t": "t1", "price": "price1", "usable": "usable1"})
    w = windows[["t0", "t1"]].assign(step=np.arange(len(windows)))
    d = a.merge(w, on="t0").merge(e, on=["id", "t1"])
    d = d[d.usable & (d.usable1 | (not both_ends)) & d.price1.between(0.0004, 0.9996)].copy()
    lo = lambda x: np.log(x / (1 - x))
    d["dy"] = lo(d.price1) - lo(d.price)
    q = d.dy.quantile([0.01, 0.99])
    d["dy"] = d.dy.clip(q.iloc[0], q.iloc[1])
    d["pw"] = (d.arm == "portwatch").astype(float)
    d["late"] = (d.t0 >= late_from).astype(float)
    d["z_lo"] = lo(d.price).abs()
    d["z_days"] = np.log(d.days)
    d["z_vol"] = np.log(d.id.map(volume))
    return d.sort_values(["step", "id"]).reset_index(drop=True)
