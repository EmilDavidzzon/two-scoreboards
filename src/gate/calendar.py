"""The step calendar set on 26 December 2026 after the first G3 result.

Points are Monday 00:00 to Friday 12:00 UTC, every 12 hours. Friday 12:00 to Monday 00:00 is one step.
A step without a Brent price at either end (holiday or hole in the data) stays in the calendar and counts as missing.
"""
from __future__ import annotations

import pandas as pd

from src.gate.coverage import BREAK, S0, S1, bars, panel


def points(start=S0, end=S1) -> pd.DatetimeIndex:
    g = pd.date_range(start, end, freq="12h")
    return g[g.day_of_week < 5]


def calendar(start=S0, end=S1) -> pd.DataFrame:
    p = points(start, end)
    return pd.DataFrame({"t0": p[:-1], "t1": p[1:]})


def usable_counts(p: pd.DataFrame, cal: pd.DataFrame) -> pd.DataFrame:
    """Contracts per arm and step: usable price at the start (and any price at the end), and usable at both ends.

    `noend` also counts contracts without a price at the end. Such a step has no odds change, so it is only a cross-check.
    """
    u = p[["id", "arm", "t", "price", "usable"]]
    d = u.rename(columns={"t": "t0"}).merge(cal.assign(step=range(len(cal))), on="t0")
    d = d.merge(u[["id", "t", "usable"]].rename(columns={"t": "t1", "usable": "usable1"}), on=["id", "t1"], how="left")
    d["priced1"] = d.usable1.notna()
    d["usable1"] = d.usable1.fillna(False).astype(bool)
    out = cal.copy()
    for lab, m in (("start", d.usable & d.priced1), ("both", d.usable & d.usable1), ("noend", d.usable)):
        k = d[m].groupby(["step", "arm"]).size().unstack(fill_value=0).reindex(range(len(cal)), fill_value=0)
        out[f"pw_{lab}"], out[f"pol_{lab}"] = k["portwatch"].to_numpy(), k["political"].to_numpy()
    return out


if __name__ == "__main__":
    cal = usable_counts(panel(), calendar())
    late = cal.t0 >= BREAK
    print("calendar steps", len(cal))
    for sym in ("BZ_F", "CL_F"):
        b = bars(sym).index
        cal[f"ok_{sym}"] = cal.t0.isin(b) & cal.t1.isin(b)
    for lab in ("start", "both", "noend"):
        m = (cal[f"pw_{lab}"] > 0) & (cal[f"pol_{lab}"] > 0)
        print(lab, "steps", int(m.sum()), "before", int((m & ~late).sum()), "after", int((m & late).sum()),
              {s: (int((m & cal[f"ok_{s}"]).sum()), round(float(cal.loc[m, f"ok_{s}"].mean()), 4)) for s in ("BZ_F", "CL_F")})
        x = cal[m & ~cal.ok_BZ_F]
        print("   missing:", [f"{a:%m-%d %H}" for a in x.t0])
    cal.to_csv("results/gate/calendar_steps.csv", index=False)
