"""G2 and G3 coverage: usable steps per arm on days when Brent trades. Odds and returns are never joined here;
Brent enters only as a yes/no for whether a price exists."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import yaml

from src.fetch.cache import RAW, ROOT
from src.fetch.polymarket import history

STEP = pd.Timedelta(hours=12)
S0, S1 = pd.Timestamp("2026-03-10", tz="UTC"), pd.Timestamp("2026-11-26", tz="UTC")
BREAK = pd.Timestamp("2026-08-01", tz="UTC")
LO, HI, MIN_DAYS = 0.03, 0.97, 3


def bars(symbol: str) -> pd.Series:
    """Hourly close indexed by the END of the bar."""
    d = json.loads((RAW / f"yahoo/{symbol}_1h.json").read_text())["chart"]["result"][0]
    s = pd.Series(d["indicators"]["quote"][0]["close"], index=pd.to_datetime(d["timestamp"], unit="s", utc=True), dtype=float)
    s = s.dropna()
    s = s[s.index.minute == 0]
    s.index = s.index + pd.Timedelta(hours=1)
    return s[~s.index.duplicated(keep="last")].sort_index()


def contracts(extra: bool = False) -> list[dict]:
    names = ["contracts"] + (["contracts_extra"] if extra else [])
    return [c for n in names for c in yaml.safe_load((ROOT / f"config/{n}.yaml").read_text())]


def panel(eligible_only: bool = True, extra: bool = False) -> pd.DataFrame:
    """Long table: one row per contract and 12-hour point with a price."""
    out = []
    for c in contracts(extra):
        if c["arm"] == "excluded" or (eligible_only and not c["eligible"]):
            continue
        h = [x for x in history(c["yes_token"], c["id"]) if x["resolution_seconds"] == 43200]
        d = pd.DataFrame(h)
        if d.empty:
            continue
        d["t"] = pd.to_datetime(d.timestamp, unit="s", utc=True)
        d = d.assign(id=c["id"], arm=c["arm"], family=c["family"], deadline=pd.Timestamp(c["deadline_utc"]))
        out.append(d[["id", "arm", "family", "t", "price", "deadline"]])
    p = pd.concat(out, ignore_index=True)
    p["days"] = (p.deadline - p.t).dt.total_seconds() / 86400
    p["usable"] = p.price.between(LO, HI) & (p.days >= MIN_DAYS)
    return p


def steps(p: pd.DataFrame) -> pd.DataFrame:
    """Contract-steps with a price at both ends, flagged by usability at the start and at both ends."""
    a = p.set_index(["id", "t"])
    e = p[["id", "t", "price", "usable"]].assign(t=lambda x: x.t - STEP).set_index(["id", "t"]).add_suffix("_end")
    return a.join(e, how="inner").reset_index()


if __name__ == "__main__":
    b = bars("BZ_F")
    trade_days = sorted({(t - pd.Timedelta(hours=1)).date() for t in b.index if (t - pd.Timedelta(hours=1)).weekday() < 5})
    n_bars = pd.Series([(t - pd.Timedelta(hours=1)).date() for t in b.index]).value_counts()
    p = panel()
    s = steps(p)
    grid = pd.date_range(S0, S1, freq="12h", inclusive="left")
    grid = pd.DatetimeIndex([t for t in grid if t.date() in set(trade_days)])
    print("grid steps on trading days", len(grid), "thin days", n_bars[n_bars < 20].sort_index().to_dict())
    for lab, use in (("start usable", s.usable), ("both ends usable", s.usable & s.usable_end)):
        k = s[use & s.t.isin(grid)].groupby(["t", "arm"]).size().unstack(fill_value=0).reindex(grid, fill_value=0)
        both = (k.portwatch > 0) & (k.political > 0)
        g = grid[both]
        at = lambda x: x in b.index
        ends = np.array([(t in b.index) and (t + STEP in b.index) for t in g])
        print(lab, "| both arms", both.sum(), "before", (both & (grid < BREAK)).sum(), "after", (both & (grid >= BREAK)).sum(),
              "| Brent both ends exact", ends.sum(), round(ends.mean(), 3),
              "| contract-steps", s[use & s.t.isin(grid)].groupby("arm").size().to_dict())
        m = pd.DataFrame({"pw": k.portwatch > 0, "pol": k.political > 0, "both": both, "n": 1, "npw": k.portwatch, "npol": k.political})
        print(m.groupby([grid.strftime("%Y-%m")]).agg({"pw": "sum", "pol": "sum", "both": "sum", "n": "sum", "npw": "mean", "npol": "mean"}).round(1))
        miss = [str(t)[:13] for t, e in zip(g, ends) if not e]
        print("missing Brent:", miss)
