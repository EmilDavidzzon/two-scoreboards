"""BVAR checked against statsmodels, scikit-learn, a direct density and the generic conjugate formula."""
import numpy as np
from scipy.stats import multivariate_t
from sklearn.decomposition import PCA
from statsmodels.tsa.api import VAR

from src.model.bvar import BVAR, companion, fevd, irf, principal_components


def data(T=200, seed=0):
    g = np.random.default_rng(seed)
    A = np.array([[0.5, 0.1, 0.0], [0.0, 0.9, 0.0], [0.2, -0.1, 0.1]])
    y = np.zeros((T, 3))
    for t in range(1, T):
        y[t] = A @ y[t - 1] + g.standard_normal(3) @ np.linalg.cholesky(np.array([[1, .3, .2], [.3, 1, .1], [.2, .1, 1]])).T
    return y


def test_components_match_sklearn():
    X = np.random.default_rng(1).standard_normal((80, 12)) @ np.random.default_rng(2).standard_normal((12, 12))
    F, L, share = principal_components(X, 3)
    Z = (X - X.mean(0)) / X.std(0)
    f = PCA(3).fit(Z)
    s = f.transform(Z)
    for j in range(3):
        assert abs(np.corrcoef(F[:, j], s[:, j])[0, 1]) > 1 - 1e-10
    assert np.allclose(share[:3], f.explained_variance_ratio_)
    assert np.allclose(F.std(0), 1)


def test_loose_prior_gives_ols_and_matches_statsmodels_irf_and_fevd():
    y = data()
    m = BVAR(y, 2, [0, 1, 0])
    B, _, _ = m.posterior(1e4)
    r = VAR(y).fit(2)
    assert np.allclose(B, r.params, atol=1e-5)
    th = irf(B, r.sigma_u, 2, 10)
    assert np.allclose(th, r.irf(10).orth_irfs, atol=1e-4)
    assert np.allclose(fevd(th)[:10].transpose(1, 0, 2), r.fevd(10).decomp, atol=1e-4)


def test_marginal_likelihood_equals_a_multivariate_t_density():
    """With one variable the marginal likelihood of the conjugate model is a multivariate Student t."""
    y = data(60)[:, :1]
    m = BVAR(y, 2, [1], intercept_var=4.0)
    for lam in (0.05, 0.3, 2.0):
        o = m.omega(lam)
        V = np.eye(m.T) + m.x @ np.diag(o) @ m.x.T
        ref = multivariate_t.logpdf(m.y[:, 0], loc=m.x @ m.b0[:, 0], shape=V * m.psi[0] / m.d, df=m.d)
        assert np.isclose(m.log_ml(lam), ref, atol=1e-6)


def test_marginal_likelihood_two_ways():
    """Eq. (A.14) against eq. (A.13)."""
    from scipy.special import multigammaln
    m = BVAR(data(90), 2, [0, 1, 0], intercept_var=10.0)
    lam, n, T, d = 0.2, m.n, m.T, m.d
    _, P, S = m.posterior(lam)
    ld = lambda M: np.linalg.slogdet(M)[1]
    a13 = (-n * T / 2 * np.log(np.pi) + multigammaln((T + d) / 2, n) - multigammaln(d / 2, n) - n / 2 * np.log(m.omega(lam)).sum()
           + d / 2 * np.log(m.psi).sum() - n / 2 * ld(P) - (T + d) / 2 * ld(np.diag(m.psi) + S))
    assert np.isclose(m.log_ml(lam), a13, atol=1e-6)


def test_draws_have_the_posterior_mean():
    m = BVAR(data(30), 2, [0, 1, 0]).fit()     # short, so that leaving out the prior scale would show
    dr, bad = m.draws(20000, np.random.default_rng(0), max_root=10)
    B, _, S = m.posterior(m.lam)
    assert bad == 0 and 0.005 < m.lam < 5
    assert np.allclose(np.mean([b for b, _ in dr], 0), B, atol=0.02)
    assert np.allclose(np.mean([s for _, s in dr], 0), (S + np.diag(m.psi)) / (m.T + m.d - m.n - 1), rtol=0.02, atol=0.01)


def test_companion_root():
    B = np.array([[0.0], [0.5], [0.3]])
    assert np.isclose(np.abs(np.linalg.eigvals(companion(B, 2))).max(), max(abs(np.roots([1, -0.5, -0.3]))))
