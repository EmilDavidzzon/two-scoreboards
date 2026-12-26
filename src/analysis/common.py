"""Joins the odds panel with oil returns and runs the main equation. First used after the preregistration commit."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src.fetch.cache import ROOT
from src.gate.coverage import BREAK, contracts, panel
from src.gate.visibility import table
from src.model.estimator import Design, block_counts, calibrated, fit, h1_h2, holm, interval
from src.model.steps import oil_steps, odds_panel

SEED, DRAWS, BLOCK = 20261226, 1999, 10


def volumes(extra=False):
    return {c["id"]: c["volume_usd"] for c in contracts(extra)}


def sample(symbol="BZ_F", points="12h", switches="drop", lo=0.03, hi=0.97, extra=False, both_ends=True, late_from=BREAK):
    """Contract-steps with the step's oil return `r` in units of trailing volatility."""
    s = oil_steps(symbol, points=points, switches=switches)
    s["r_lag"], s["r_lead"] = s.r.shift(1), s.r.shift(-1)
    s = s[s.r.notna()].reset_index(drop=True)
    p = panel(extra=extra)
    p["usable"] &= p.price.between(lo, hi)
    d = odds_panel(p, s, volumes(extra), both_ends=both_ends, late_from=late_from)
    return d.join(s[["r", "ret", "vol", "r_lag", "r_lead"]], on="step")


def null_p():
    return json.loads((ROOT / "results/gate/power.json").read_text())["h2_null_p"]


def estimate(d: pd.DataFrame, others=(), draws=DRAWS, seed=SEED, late=None) -> dict:
    """Main equation on a sample made by `sample`. `late` replaces the Late dummy with another step series."""
    D = Design(d.assign(after=d.late) if late is None else d.assign(late=late, after=d.late))
    g = D.d.groupby("step")
    r = g.r.first().to_numpy()
    counts = block_counts(D.T, draws, BLOCK, np.random.default_rng(seed))
    ex = [g[o].first().to_numpy() for o in others]
    b, bs = fit(D, r, D.d.dy.to_numpy()[:, None], counts, ex)
    th, p1, b2, p2 = (float(x[0]) for x in h1_h2(b, bs, D.mean_late))
    ths = bs[:, 1, 0] + bs[:, 2, 0] * D.mean_late
    p2c = calibrated(p2, null_p())
    adj = holm([p1, p2c])
    lo1, hi1 = interval(th, ths)
    lo2, hi2 = interval(b2, bs[:, 2, 0])
    step_late = g.after.first() > 0.5
    out = dict(theta1=th, theta1_lo=lo1, theta1_hi=hi1, p1=p1, b1=float(b[1, 0]), b2=b2, b2_lo=lo2, b2_hi=hi2, p2=p2,
               p2_calibrated=p2c, p1_holm=float(adj[0]), p2_holm=float(adj[1]), mean_late=float(D.mean_late), steps=int(D.T),
               steps_early=int((~step_late).sum()), steps_late=int(step_late.sum()), rows=int(D.n),
               contracts_pw=int(D.d[D.d.pw == 1].id.nunique()), contracts_pol=int(D.d[D.d.pw == 0].id.nunique()))
    for i, o in enumerate(others):
        out[f"pw_{o}"] = float(b[11 + i, 0])
    return out


def match(d: pd.DataFrame, gap=0.5, factor=2.0):
    """Pair each PortWatch row with political rows of the same step that have similar odds and time to the deadline."""
    lo = np.log(d.price / (1 - d.price))
    a = d.assign(lo=lo, row=np.arange(len(d)))
    pw, pol = a[a.pw == 1], a[a.pw == 0]
    m = pw[["step", "row", "lo", "days", "t0"]].merge(pol[["step", "row", "lo", "days"]], on="step", suffixes=("", "_pol"))
    m = m[((m.lo - m.lo_pol).abs() <= gap) & (m.days / m.days_pol).between(1 / factor, factor)]
    n_pw = m.groupby("step").row.nunique()
    m["w"] = 1 / m.step.map(n_pw) / m.groupby("row").row_pol.transform("size")
    w = np.zeros(len(d))
    np.add.at(w, m.row.to_numpy(), m.w.to_numpy())
    np.add.at(w, m.row_pol.to_numpy(), m.w.to_numpy())
    matched = np.isin(np.arange(len(d)), m.row.unique())
    late = (d.t0 >= BREAK).to_numpy()
    is_pw = (d.pw == 1).to_numpy()
    share = {"early": float(matched[is_pw & ~late].mean()), "late": float(matched[is_pw & late].mean()),
             "pw_rows": int(is_pw.sum()), "pw_matched": int(matched.sum())}
    return d.assign(w=w)[w > 0].reset_index(drop=True), share


def darkness(t: pd.Series) -> np.ndarray:
    """Minus the log of visible over estimated tankers, linear in time between the midpoints of the published windows."""
    e = table()
    mid = e.start + (e.end + pd.Timedelta(days=1) - e.start) / 2
    y = (-np.log(e.ratio)).groupby(mid).mean().sort_index()
    x = (pd.DatetimeIndex(y.index).tz_localize("UTC") - pd.Timestamp("2026-01-01", tz="UTC")) / pd.Timedelta(days=1)
    return np.interp(((t - pd.Timestamp("2026-01-01", tz="UTC")) / pd.Timedelta(days=1)).to_numpy(), x, y.to_numpy())
