"""Bayesian VAR with a Minnesota prior whose tightness maximises the marginal likelihood.

Equation numbers refer to Giannone, Lenza and Primiceri, ECB Working Paper 1494.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import multigammaln


def principal_components(X, k):
    """Factors as in Stock and Watson: standardise, then the first k components, scaled to unit variance."""
    Z = (X - X.mean(0)) / X.std(0)
    U, s, Vt = np.linalg.svd(Z, full_matrices=False)
    F = U[:, :k] * np.sqrt(len(X))
    L = Vt[:k].T * s[:k] / np.sqrt(len(X))
    sign = np.sign(L.sum(0))
    return F * sign, L * sign, s ** 2 / (s ** 2).sum()


def lagged(Y, p):
    T = len(Y)
    X = np.column_stack([np.ones(T - p)] + [Y[p - s:T - s] for s in range(1, p + 1)])
    return Y[p:], X


def ar1_variance(Y):
    out = []
    for j in range(Y.shape[1]):
        y, x = Y[1:, j], np.column_stack([np.ones(len(Y) - 1), Y[:-1, j]])
        e = y - x @ np.linalg.lstsq(x, y, rcond=None)[0]
        out.append(e @ e / (len(y) - 2))
    return np.array(out)


class BVAR:
    def __init__(self, Y, p, own_lag_mean, intercept_var=1e6):
        self.p, self.n = p, Y.shape[1]
        self.y, self.x = lagged(Y, p)
        self.T, self.k = self.x.shape
        self.psi = ar1_variance(Y)
        self.d = self.n + 2
        self.b0 = np.zeros((self.k, self.n))
        self.b0[1:self.n + 1] = np.diag(own_lag_mean)
        self.cvar = intercept_var
        self.lam = None

    def omega(self, lam):
        """Diagonal of Omega: lambda^2 (d - n - 1) / (s^2 psi_j), Section 3."""
        lags = np.repeat(np.arange(1, self.p + 1), self.n)
        return np.r_[self.cvar, lam ** 2 * (self.d - self.n - 1) / (lags ** 2 * np.tile(self.psi, self.p))]

    def posterior(self, lam):
        """Eqs. (A.8) and (A.9). S does not include the prior scale Psi, which `draws` adds."""
        o = self.omega(lam)
        P = self.x.T @ self.x + np.diag(1 / o)
        B = np.linalg.solve(P, self.x.T @ self.y + self.b0 / o[:, None])
        e = self.y - self.x @ B
        S = e.T @ e + ((B - self.b0) / o[:, None]).T @ (B - self.b0)
        return B, P, S

    def log_ml(self, lam):
        """Log marginal likelihood, eq. (A.14)."""
        n, T, d = self.n, self.T, self.d
        _, _, S = self.posterior(lam)
        D = np.sqrt(self.omega(lam))
        ev1 = np.linalg.eigvalsh((self.x * D).T @ (self.x * D))
        q = 1 / np.sqrt(self.psi)
        ev2 = np.linalg.eigvalsh(S * q[:, None] * q)
        return (-n * T / 2 * np.log(np.pi) + multigammaln((T + d) / 2, n) - multigammaln(d / 2, n)
                - T / 2 * np.log(self.psi).sum() - n / 2 * np.log1p(np.maximum(ev1, 0)).sum()
                - (T + d) / 2 * np.log1p(np.maximum(ev2, 0)).sum())

    def fit(self):
        r = minimize_scalar(lambda a: -self.log_ml(np.exp(a)), bounds=(np.log(0.005), np.log(5)), method="bounded",
                            options=dict(xatol=1e-6))
        self.lam = float(np.exp(r.x))
        return self

    def draws(self, m, rng, max_root=1.0):
        """Posterior draws of (B, Sigma). Explosive draws are thrown away and counted."""
        B, P, S = self.posterior(self.lam)
        Lp = np.linalg.cholesky(np.linalg.inv(P))
        Ls = np.linalg.cholesky(np.linalg.inv(S + np.diag(self.psi)))
        df, out, bad = self.T + self.d, [], 0
        while len(out) < m:
            A = np.zeros((self.n, self.n))
            A[np.tril_indices(self.n, -1)] = rng.standard_normal(self.n * (self.n - 1) // 2)
            A[np.diag_indices(self.n)] = np.sqrt(rng.chisquare(df - np.arange(self.n)))
            C = Ls @ A
            Sigma = np.linalg.inv(C @ C.T)
            b = B + Lp @ rng.standard_normal((self.k, self.n)) @ np.linalg.cholesky(Sigma).T
            if np.abs(np.linalg.eigvals(companion(b, self.p))).max() > max_root:
                bad += 1
                if bad > 50 * m:
                    raise RuntimeError("nearly every draw is explosive")
                continue
            out.append((b, Sigma))
        return out, bad


def companion(B, p):
    n = B.shape[1]
    F = np.zeros((n * p, n * p))
    F[:n] = B[1:].T
    F[n:, :-n] = np.eye(n * (p - 1))
    return F


def irf(B, Sigma, p, H):
    """Responses to one-standard-deviation Cholesky shocks, H + 1 x variable x shock."""
    n = B.shape[1]
    F, P = companion(B, p), np.linalg.cholesky(Sigma)
    out, M = [], np.eye(n * p)
    for _ in range(H + 1):
        out.append(M[:n, :n] @ P)
        M = M @ F
    return np.array(out)


def fevd(theta):
    """Share of the forecast error variance 1 .. H + 1 days ahead, horizon x variable x shock."""
    c = np.cumsum(theta ** 2, axis=0)
    return c / c.sum(2, keepdims=True)
