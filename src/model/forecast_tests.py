"""Clark-West, Diebold-Mariano with the small-sample correction, and the smallest detectable gain."""
import numpy as np
from scipy import stats


def lrv(d, lags, kernel="bartlett"):
    """Long-run variance of the mean of d, times len(d)."""
    e = d - d.mean()
    n = len(e)
    v = e @ e / n
    for j in range(1, lags + 1):
        v += 2 * (1 - j / (lags + 1) if kernel == "bartlett" else 1) * (e[j:] @ e[:-j]) / n
    return v


def clark_west(y, small, large, h):
    """Eq. (2.1) in Clark and West: one-sided test that the larger set forecasts better."""
    f = (y - small) ** 2 - ((y - large) ** 2 - (small - large) ** 2)
    if np.allclose(f, 0):
        return 0.0, 0.5
    t = f.mean() / np.sqrt(lrv(f, h - 1) / len(f))
    return float(t), float(stats.norm.sf(t))


def diebold_mariano(y, small, large, h):
    """Positive when the larger set has the lower squared error. Harvey, Leybourne and Newbold correction."""
    d = (y - small) ** 2 - (y - large) ** 2
    n = len(d)
    if np.allclose(d, 0):
        return 0.0, 0.5
    v = lrv(d, h - 1, "rectangular")
    if v <= 0:
        v = lrv(d, h - 1)
    t = d.mean() / np.sqrt(v / n) * np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    return float(t), float(stats.t.sf(t, n - 1))


def detectable_gain(y, small, large, bench, h, size=0.05, power=0.80):
    """Gain in out-of-sample R2 that the one-sided test would find with the given power."""
    d = (y - small) ** 2 - (y - large) ** 2
    se = np.sqrt(lrv(d, h - 1) / len(d))
    return float((stats.norm.ppf(1 - size) + stats.norm.ppf(power)) * se / np.mean((y - bench) ** 2))
