"""H3: Bayesian FAVAR with two odds indices (section 8 of the preregistration)."""
from __future__ import annotations

import json
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import pandas as pd
import statsmodels.api as sm

from src.analysis.common import SEED
from src.fetch.cache import ROOT
from src.model.bvar import BVAR, fevd, irf, principal_components
from src.model.daily import daily, market_panel

P, H, DRAWS = 5, 20, 5000


def state_data(start=None):
    d = daily()
    d = d[:d.index[d.pol.notna() & d.pw.notna()][-1]]
    filled = int(d[["pol", "pw"]].isna().any(axis=1).sum())
    d[["pol", "pw"]] = d[["pol", "pw"]].ffill()
    if start is not None:
        d = d[start:]
    d = d[d.pol.notna() & d.pw.notna()]
    return d, market_panel(d.index), filled


def order(k, name):
    f = [f"f{i + 1}" for i in range(k)]
    return {"political first": f + ["pol", "pw", "brent"], "portwatch first": f + ["pw", "pol", "brent"],
            "odds before factors, political first": ["pol", "pw"] + f + ["brent"],
            "odds before factors, portwatch first": ["pw", "pol"] + f + ["brent"]}[name]


def bands(x):
    q = np.quantile(x, [0.025, 0.05, 0.16, 0.5, 0.84, 0.95, 0.975], axis=0)
    return {k: v.round(6).tolist() for k, v in zip(["q025", "lo90", "lo68", "median", "hi68", "hi90", "q975"], q)}


def model(d, x, k, name, draws=DRAWS):
    F, _, share = principal_components(x.to_numpy(), k)
    s = pd.DataFrame(F, index=d.index, columns=[f"f{i + 1}" for i in range(k)]).join(d[["pol", "pw", "brent"]])[order(k, name)]
    m = BVAR(s.to_numpy(), P, [1.0 if c in ("pol", "pw") else 0.0 for c in s]).fit()
    dr, bad = m.draws(draws, np.random.default_rng(SEED))
    ip, iw, ib = (list(s).index(c) for c in ("pol", "pw", "brent"))
    th = np.array([irf(B, S, P, H) for B, S in dr])
    fv = np.array([fevd(t)[:, ib] for t in th])                       # variance share after 1 .. H + 1 days
    lev = np.cumsum(th[:, :, ib], axis=1)                              # Brent level, per cent
    out = dict(order=list(s), factors=k, days=len(s), lam=m.lam, explosive=bad, draws=draws, panel_share=share[:k].tolist(),
               fevd_days=list(range(1, H + 2)), prob_h3=float((fv[:, 9, ip] > fv[:, 9, iw]).mean()))
    for c, i in (("pol", ip), ("pw", iw)):
        out[f"fevd_{c}"] = bands(fv[:, :, i])
        out[f"irf_brent_{c}"] = bands(lev[:, :, i])
        out[f"irf_own_{c}"] = bands(th[:, :, i, i])
    out["fevd_brent"] = bands(fv[:, :, ib])
    return out, s


def local_projections(s, H=H):
    """Cumulative Brent response to one-standard-deviation surprises with the same controls and ordering (Jorda)."""
    L = pd.concat([s.shift(j).add_suffix(f"_l{j}") for j in range(1, P + 1)], axis=1)
    cols, out = list(s), {}
    for shock in ("pol", "pw"):
        before = cols[:cols.index(shock)]
        first = pd.concat([s[before], L], axis=1).dropna()
        u = sm.OLS(s.loc[first.index, shock], sm.add_constant(first)).fit().resid
        rows = []
        for h in range(H + 1):
            y = s.brent.rolling(h + 1).sum().shift(-h).loc[first.index]
            X = sm.add_constant(pd.concat([s.loc[first.index, [shock] + before], L.loc[first.index]], axis=1))
            ok = y.notna()
            r = sm.OLS(y[ok], X[ok]).fit(cov_type="HAC", cov_kwds=dict(maxlags=h + 1, use_correction=True))
            b, se = r.params[shock] * u.std(), r.bse[shock] * u.std()
            rows.append([b, b - 1.645 * se, b + 1.645 * se])
        out[shock] = dict(zip(["est", "lo90", "hi90"], np.array(rows).T.round(6).tolist()))
    return out


if __name__ == "__main__":
    d, x, filled = state_data()
    out = {"meta": dict(first=str(d.index[0]), last=str(d.index[-1]), days=len(d), filled_days=filled, panel=x.shape[1], lags=P)}
    names = ["political first", "portwatch first", "odds before factors, political first", "odds before factors, portwatch first"]
    out["main"] = {}
    for n in names:
        out["main"][n], s = model(d, x, 3, n)
        if n == "political first":
            out["local_projections"] = local_projections(s)
    out["factors"] = {f"{k} factors, {n}": model(d, x, k, n)[0] for k in (2, 5) for n in names[:2]}
    d2, x2, _ = state_data("2026-04-22")
    out["from_22_april"] = {n: model(d2, x2, 3, n)[0] for n in names[:2]}
    out["h3_supported"] = all(out["main"][n]["prob_h3"] >= 0.95 for n in names[:2])
    (ROOT / "results/favar.json").write_text(json.dumps(out))
    print(out["meta"], "H3 supported:", out["h3_supported"])
    for g in ("main", "factors", "from_22_april"):
        for n, m in out[g].items():
            f = lambda c: [round(m[f"fevd_{c}"][q][9] * 100, 1) for q in ("median", "lo90", "hi90")]
            i = lambda c: [round(m[f"irf_brent_{c}"][q][9], 2) for q in ("median", "lo90", "hi90")]
            print(f"{g:14s} {n:40s} lam {m['lam']:.3f} expl {m['explosive']:6d} days {m['days']} P {m['prob_h3']:.3f} pol {f('pol')} pw {f('pw')} irf10 {i('pol')} {i('pw')}")
    lp = out["local_projections"]
    print({c: [round(lp[c][q][9], 2) for q in ("est", "lo90", "hi90")] for c in lp})
