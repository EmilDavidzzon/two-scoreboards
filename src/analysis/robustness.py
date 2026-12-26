"""All robustness checks listed in section 7 of the preregistration."""
from __future__ import annotations

import json
import os
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import pandas as pd

from src.analysis.common import SEED, darkness, estimate, sample
from src.fetch.cache import ROOT
from src.model.estimator import Design, fit

KEEP = ["theta1", "theta1_lo", "theta1_hi", "p1", "b2", "b2_lo", "b2_hi", "p2", "p2_calibrated", "steps", "steps_early", "steps_late",
        "rows", "contracts_pw", "contracts_pol"]


def variant(name: str) -> dict:
    kw, late = {}, None
    if name == "wti":
        kw = dict(symbol="CL_F")
    elif name == "daily":
        kw = dict(points="24h")
    elif name == "limits":
        kw = dict(lo=0.05, hi=0.95)
    elif name == "extra":
        kw = dict(extra=True)
    elif name == "break_july":
        kw = dict(late_from=pd.Timestamp("2026-07-01", tz="UTC"))
    elif name == "break_september":
        kw = dict(late_from=pd.Timestamp("2026-09-01", tz="UTC"))
    elif name == "jumps_kept":
        kw = dict(switches="keep")
    elif name == "jumps_adjusted":
        kw = dict(switches="adjust")
    elif name == "start_only":
        kw = dict(both_ends=False)
    d = sample(**kw)
    others = ()
    if name == "lead_lag":
        d = d[d.r_lag.notna() & d.r_lead.notna()].reset_index(drop=True)
        others = ("r_lag", "r_lead")
    if name == "darkness":
        late = darkness(d.t0)
    e = estimate(d, others=others, late=late)
    return {"name": name} | {k: e[k] for k in KEEP} | {k: v for k, v in e.items() if k.startswith("pw_r_")}


def without(cid: str) -> dict:
    d = sample()
    row = d[d.id == cid].iloc[0]
    e = estimate(d[d.id != cid].reset_index(drop=True))
    return {"id": cid, "arm": row.arm, "family": row.family} | {k: e[k] for k in KEEP}


def placebo(n: int = 200) -> dict:
    d = sample()
    D = Design(d)
    t = D.d.groupby("step").t0.first().reset_index(drop=True)
    r = D.d.groupby("step").r.first().to_numpy()
    y = D.d.dy.to_numpy()[:, None]
    real = float(fit(D, r, y)[0][2, 0])
    pick = np.random.default_rng(SEED).integers(40, len(t) - 40, size=n)
    est = []
    for k in pick:
        E = Design(d.assign(late=(d.t0 >= t[k]).astype(float)))
        est.append(float(fit(E, r, y)[0][2, 0]))
    est = np.array(est)
    return dict(n=n, estimate=real, share_at_least=float((est >= real).mean()), dates=[f"{t[k]:%Y-%m-%dT%H}" for k in pick], b2=est.round(6).tolist())


NAMES = ["wti", "daily", "lead_lag", "limits", "extra", "break_july", "break_september", "darkness", "jumps_kept", "jumps_adjusted", "start_only"]

if __name__ == "__main__":
    ids = sorted(sample().id.unique())
    with ProcessPoolExecutor(8) as ex:
        v, w = list(ex.map(variant, NAMES)), list(ex.map(without, ids))
    out = {"variants": v, "leave_one_out": w, "placebo": placebo()}
    (ROOT / "results/robustness.json").write_text(json.dumps(out, indent=1))
    f = pd.DataFrame(v)
    print(f[["name", "theta1", "theta1_lo", "theta1_hi", "p1", "b2", "b2_lo", "b2_hi", "p2", "p2_calibrated", "steps", "rows"]].round(4).to_string())
    print(f[["name"] + [c for c in f if c.startswith("pw_r")]].dropna().round(4).to_string())
    g = pd.DataFrame(w)
    print("leave one out:", len(g), g[["theta1", "b2", "p1", "p2_calibrated"]].agg(["min", "max"]).round(4).to_string())
    print("placebo share", out["placebo"]["share_at_least"], out["placebo"]["estimate"])
