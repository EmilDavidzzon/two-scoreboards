"""Equations on simulated data, checked against statsmodels and hand calculations. No real odds or prices."""
import numpy as np
import pandas as pd
import statsmodels.api as sm

from src.analysis.common import match
from src.model.estimator import (Design, block_counts, calibrated, fit, grouped_bootstrap, h1_h2, holm, interval, p_two_sided)


def fake(T=60, n=14, seed=1, b1=0.0, b2=0.0, beta=-0.1, noise=0.05):
    g = np.random.default_rng(seed)
    r = g.standard_normal(T)
    rows = []
    for t in range(T):
        for i in range(n):
            if g.random() < 0.75:
                pw, late = float(i < 4), float(t >= T // 2)
                price = g.uniform(0.05, 0.95)
                rows.append(dict(step=t, id=f"c{i}", arm="portwatch" if pw else "political", pw=pw, late=late, price=price,
                                 z_lo=abs(np.log(price / (1 - price))), z_days=np.log(g.uniform(3, 90)), z_vol=10 + i % 5, r=r[t]))
    d = pd.DataFrame(rows)
    d["days"] = np.exp(d.z_days)
    d["t0"] = pd.Timestamp("2026-07-01", tz="UTC") + pd.to_timedelta(d.step, unit="D")
    d["dy"] = beta * d.r + b1 * d.r * d.pw + b2 * d.r * d.pw * d.late + noise * g.standard_normal(len(d))
    return d


def wls(d, w):
    """Same equation with explicit dummies in statsmodels."""
    z = d[["z_lo", "z_days", "z_vol"]] - d[["z_lo", "z_days", "z_vol"]].mean()
    X = pd.DataFrame({"pw_late": d.pw * d.late, "r_pw": d.r * d.pw, "r_pw_late": d.r * d.pw * d.late, "z_lo": z.z_lo, "z_days": z.z_days})
    for c in z:
        X["r_" + c], X["rl_" + c] = d.r * z[c], d.r * d.late * z[c]
    D = pd.concat([X, pd.get_dummies(d.id, dtype=float), pd.get_dummies(d.step, prefix="s", dtype=float).iloc[:, 1:]], axis=1)
    return sm.WLS(d.dy, D, weights=w).fit().params


def test_equation_matches_statsmodels():
    d = fake(b1=0.05, b2=0.03)
    D = Design(d)
    r = D.d.groupby("step").r.first().to_numpy()
    b, _ = fit(D, r, D.d.dy.to_numpy()[:, None])
    ref = wls(D.d, D.w)
    assert np.allclose(b[:5, 0], ref[["pw_late", "r_pw", "r_pw_late", "z_lo", "z_days"]], atol=1e-6)


def test_arms_have_equal_weight():
    D = Design(fake())
    w = D.d.assign(w=D.w).groupby(["step", "pw"]).w.sum()
    assert np.allclose(w, 1)


def test_bootstrap_draw_equals_a_refit_with_repeated_steps():
    d = fake(T=30)
    D = Design(d)
    r = D.d.groupby("step").r.first().to_numpy()
    counts = block_counts(D.T, 3, 5, np.random.default_rng(0))
    _, bs = fit(D, r, D.d.dy.to_numpy()[:, None], counts)
    parts, k = [], 0
    for t, c in enumerate(counts[1].astype(int)):
        for _ in range(c):
            parts.append(D.d[D.s == t].assign(step=k))
            k += 1
    e = pd.concat(parts, ignore_index=True)
    # keep the centring of the full sample, as the bootstrap does
    for c in ("z_lo", "z_days", "z_vol"):
        e[c] = e[c] - D.d[c].mean() + e[c].mean() * 0
    z = e[["z_lo", "z_days", "z_vol"]]
    X = np.column_stack([e.pw * e.late, e.r * e.pw, e.r * e.pw * e.late, z.z_lo, z.z_days] + [e.r * z[c] for c in z] + [e.r * e.late * z[c] for c in z])
    X = np.column_stack([X, pd.get_dummies(e.id, dtype=float), pd.get_dummies(e.step, dtype=float).iloc[:, 1:]])
    w = np.sqrt(1 / e.groupby(["step", "arm"]).id.transform("size").to_numpy(float))
    ref = np.linalg.lstsq(X * w[:, None], e.dy.to_numpy() * w, rcond=None)[0]
    assert np.allclose(bs[1, :3, 0], ref[:3], atol=1e-5)


def test_block_lengths():
    c = block_counts(200, 400, 10, np.random.default_rng(0))
    assert np.allclose(c.sum(1), 200)
    assert abs(c.mean() - 1) < 1e-9


def test_recovers_known_effects():
    e = [fit(Design(d := fake(T=200, seed=s, b1=0.04, b2=0.06)), Design(d).d.groupby("step").r.first().to_numpy(),
             Design(d).d.dy.to_numpy()[:, None])[0][1:3, 0] for s in range(10)]
    assert np.allclose(np.mean(e, 0), [0.04, 0.06], atol=0.006)


def test_p_values_and_interval_agree():
    g = np.random.default_rng(0)
    draws = 0.3 + 0.15 * g.standard_normal(1999)
    p, (lo, hi) = p_two_sided(0.3, draws), interval(0.3, draws)
    assert (p < 0.05) == (lo > 0)
    b, bs = np.array([[0.0], [0.1], [0.2]]), np.array([[0.0], [0.1], [0.2]]) + 0.1 * g.standard_normal((1999, 3, 1))
    th, p1, b2, p2 = h1_h2(b, bs, 0.5)
    assert np.isclose(th[0], 0.2) and np.isclose(p2[0], (1 + (bs[:, 2, 0] - 0.2 >= 0.2).sum()) / 2000)


def test_holm_and_calibration():
    assert np.allclose(holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
    assert np.isclose(calibrated(0.02, [0.01, 0.02, 0.03, 0.04]), 3 / 5)


def test_one_arm_regression():
    d = fake()
    d = d[d.pw == 0]
    s = np.unique(d.step, return_inverse=True)[1]
    X = np.column_stack([d.r, pd.get_dummies(d.id, dtype=float)])
    w = 1 / np.bincount(s)[s]
    b, _ = grouped_bootstrap(X, d.dy.to_numpy(), w, s, block_counts(s.max() + 1, 5, 5, np.random.default_rng(0)))
    assert np.allclose(b, sm.WLS(d.dy.to_numpy(), X, weights=w).fit().params, atol=1e-6)


def test_matching_by_hand():
    t0 = pd.Timestamp("2026-08-02", tz="UTC")
    d = pd.DataFrame(dict(step=0, id=list("abcde"), arm=["portwatch"] * 2 + ["political"] * 3, pw=[1, 1, 0, 0, 0],
                          price=[0.5, 0.9, 0.5, 0.6, 0.5], days=[10, 10, 19, 6, 21], t0=t0))
    m, share = match(d)
    assert list(m.id) == ["a", "c", "d"] and np.allclose(m.w, [1, 0.5, 0.5]) and share["late"] == 0.5
