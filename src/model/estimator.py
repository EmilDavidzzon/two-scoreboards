"""Weighted regression with contract and step effects, and a stationary block bootstrap over steps.

Step effects are removed by demeaning within the step. A resampled step keeps all its contracts, so a bootstrap
sample is the same regression with step counts as weights, and the cross-products can be summed step by step.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

Z = ["z_lo", "z_days", "z_vol"]
NAMES = ["pw_late", "r_pw", "r_pw_late", "z_lo", "z_days"] + [f"r_{z}" for z in Z] + [f"r_{z}_late" for z in Z]


class Design:
    """Fixed parts of the design. Steps with only one arm are dropped. A column `w` replaces the equal arm weights."""

    def __init__(self, d: pd.DataFrame):
        both = d.groupby("step").pw.agg(["min", "max"])
        d = d[d.step.isin(both.index[(both["min"] == 0) & (both["max"] == 1)])].reset_index(drop=True)
        self.d = d
        self.steps, self.s = np.unique(d.step, return_inverse=True)
        self.T, self.n = len(self.steps), len(d)
        ids, self.c = np.unique(d.id, return_inverse=True)
        self.C = np.eye(len(ids))[self.c]
        w = d.w.to_numpy(float) if "w" in d else 1 / d.groupby(["step", "arm"]).id.transform("size").to_numpy(float)
        self.w = w
        self.wsum = np.bincount(self.s, w)
        self.pw, self.late = d.pw.to_numpy(), d.late.to_numpy()
        zz = d[Z].to_numpy()
        self.z = zz - zz.mean(0)
        self.late_t = np.bincount(self.s, self.late) / np.bincount(self.s)
        self.mean_late = self.late_t.mean()

    def demean(self, X):
        out = np.empty_like(X, dtype=float)
        for j in range(X.shape[1]):
            out[:, j] = X[:, j] - (np.bincount(self.s, self.w * X[:, j]) / self.wsum)[self.s]
        return out

    def regressors(self, r_t, others=()):
        """`others` are further step series (a lead and a lag of the oil return), each interacted with the PortWatch arm."""
        r = r_t[self.s]
        X = np.column_stack([self.pw * self.late, r * self.pw, r * self.pw * self.late, self.z[:, :2],
                             r[:, None] * self.z, (r * self.late)[:, None] * self.z])
        return np.column_stack([X] + [o[self.s] * self.pw for o in others] + [self.C])

    def crossproducts(self, r_t, Y, others=()):
        """Per-step X'WX and X'WY after step demeaning."""
        X = self.demean(self.regressors(r_t, others))
        Y = self.demean(Y)
        k, m = X.shape[1], Y.shape[1]
        A, B = np.zeros((self.T, k, k)), np.zeros((self.T, k, m))
        edges = np.flatnonzero(np.r_[True, np.diff(self.s) > 0, True])
        for t in range(self.T):
            a, b = edges[t], edges[t + 1]
            Xw = X[a:b] * self.w[a:b, None]
            A[t], B[t] = X[a:b].T @ Xw, Xw.T @ Y[a:b]
        return A, B


def block_counts(T: int, draws: int, mean_block: float, rng) -> np.ndarray:
    """Stationary bootstrap (Politis and Romano 1994): how often each step appears in each draw."""
    idx = np.empty((draws, T), dtype=np.int64)
    idx[:, 0] = rng.integers(T, size=draws)
    new, start = rng.random((draws, T)) < 1 / mean_block, rng.integers(T, size=(draws, T))
    for j in range(1, T):
        idx[:, j] = np.where(new[:, j], start[:, j], (idx[:, j - 1] + 1) % T)
    off = idx + np.arange(draws)[:, None] * T
    return np.bincount(off.ravel(), minlength=draws * T).reshape(draws, T).astype(float)


def solve(A, B):
    k = A.shape[-1]
    ridge = 1e-9 * np.trace(A, axis1=-2, axis2=-1)[..., None, None] / k * np.eye(k)
    return np.linalg.solve(A + ridge, B)


def fit(design: Design, r_t, Y, counts=None, others=()):
    """Point estimates (k x m) and, with counts, bootstrap estimates of the first three coefficients (draws x 3 x m)."""
    A, B = design.crossproducts(r_t, Y, others)
    k, m = A.shape[1], B.shape[2]
    b = solve(A.sum(0), B.sum(0))
    if counts is None:
        return b, None
    AA = (counts @ A.reshape(design.T, -1)).reshape(-1, k, k)
    BB = (counts @ B.reshape(design.T, -1)).reshape(-1, k, m)
    return b, solve(AA, BB)[:, :3]


def h1_h2(b, bs, mean_late):
    """H1: b1 + b2 * mean(Late), two-sided. H2: b2 > 0, one-sided. Centred bootstrap p-values."""
    th1, th1s = b[1] + b[2] * mean_late, bs[:, 1] + bs[:, 2] * mean_late
    n = len(bs) + 1
    p1 = (1 + (np.abs(th1s - th1) >= np.abs(th1)).sum(0)) / n
    p2 = (1 + ((bs[:, 2] - b[2]) >= b[2]).sum(0)) / n
    return th1, p1, b[2], p2


def grouped_bootstrap(X, y, w, step, counts):
    """Weighted least squares without step effects, with the same bootstrap over steps. Returns estimates and draws."""
    T, k = counts.shape[1], X.shape[1]
    A, B = np.zeros((T, k * k)), np.zeros((T, k))
    xx = (X[:, :, None] * X[:, None, :] * w[:, None, None]).reshape(len(X), -1)
    np.add.at(A, step, xx)
    np.add.at(B, step, X * (w * y)[:, None])
    b = solve(A.sum(0).reshape(k, k), B.sum(0)[:, None])[:, 0]
    return b, solve((counts @ A).reshape(-1, k, k), (counts @ B)[..., None])[..., 0]


def p_two_sided(est, draws):
    return float((1 + (np.abs(draws - est) >= abs(est)).sum()) / (len(draws) + 1))


def interval(est, draws, level=0.95):
    """Symmetric interval that agrees with the two-sided p-value."""
    h = float(np.quantile(np.abs(draws - est), level))
    return float(est - h), float(est + h)


def holm(p):
    """Holm-adjusted p-values, in the order given."""
    p = np.asarray(p, float)
    o, m = np.argsort(p), len(p)
    adj = np.minimum(1, np.maximum.accumulate((m - np.arange(m)) * p[o]))
    out = np.empty(m)
    out[o] = adj
    return out


def calibrated(p, null):
    """Rank of a bootstrap p-value among simulated p-values without a gap."""
    null = np.asarray(null)
    return float((1 + (null <= p).sum()) / (len(null) + 1))
