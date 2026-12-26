"""Look-ahead checks and test statistics on simulated data."""
import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

from src.analysis import forecast
from src.model.forecast_tests import clark_west, diebold_mariano, lrv


def test_no_look_ahead_in_the_walk():
    """Changing anything after the forecast date must leave the forecast as it was."""
    g = np.random.default_rng(0)
    X, y = g.standard_normal((112, 6)), g.standard_normal(112)
    for h in (1, 5):
        a = forecast.walk(X, y, h, "Ridge", first=105)
        X2, y2 = X.copy(), y.copy()
        i = 107
        X2[i + 1:] += 50
        y2[i - h + 1:] += 50          # targets of these rows are realised after day i
        b = forecast.walk(X2, y2, h, "Ridge", first=105)
        k = a["days"].index(i)
        assert np.isclose(a["pred"][k], b["pred"][k])
        y2[i - h] += 50               # the last target known on day i does matter
        c = forecast.walk(X2, y2, h, "Ridge", first=105)
        assert not np.isclose(a["pred"][k], c["pred"][k])


def test_inner_split_has_the_gap():
    from sklearn.model_selection import TimeSeriesSplit
    for h in (1, 5):
        for tr, te in TimeSeriesSplit(3, gap=h).split(np.zeros(90)):
            assert te[0] - tr[-1] == h + 1


def test_clark_west_equals_a_regression_on_a_constant():
    g = np.random.default_rng(1)
    y, a, b = g.standard_normal((3, 80))
    f = (y - a) ** 2 - ((y - b) ** 2 - (a - b) ** 2)
    for h in (1, 5):
        r = sm.OLS(f, np.ones(80)).fit(cov_type="HAC", cov_kwds=dict(maxlags=h - 1)) if h > 1 else sm.OLS(f, np.ones(80)).fit(cov_type="HC0")
        assert np.isclose(clark_west(y, a, b, h)[0], r.tvalues[0])


def test_diebold_mariano_by_hand():
    g = np.random.default_rng(2)
    y, a, b = g.standard_normal((3, 80))
    d = (y - a) ** 2 - (y - b) ** 2
    t = d.mean() / np.sqrt(d.var() / 80) * np.sqrt(79 / 80)
    assert np.isclose(diebold_mariano(y, a, b, 1)[0], t)
    assert lrv(d, 0) == pytest.approx(d.var())


def test_a_useful_extra_variable_is_found():
    g = np.random.default_rng(3)
    X = g.standard_normal((200, 3))
    y = 0.8 * X[:, 2] + 0.5 * g.standard_normal(200)
    a, b = forecast.walk(X[:, :2], y, 1, "Ridge"), forecast.walk(X, y, 1, "Ridge")
    assert clark_west(y[a["days"]], a["pred"], b["pred"], 1)[1] < 0.001


def test_hazard_index_by_hand(monkeypatch):
    from src.model.daily import odds_index
    p = pd.DataFrame(dict(t=pd.Timestamp("2026-06-02", tz="UTC"), arm=["political", "political", "portwatch"], price=[0.3, 0.5, 0.2],
                          days=[30.0, 60.0, 60.0], usable=True))
    o = odds_index(p).iloc[0]
    hz = (-np.log(0.7) / 30 - np.log(0.5) / 60) / 2
    q = 1 - np.exp(-60 * hz)
    assert np.isclose(o.pol, np.log(q / (1 - q))) and np.isclose(o.pw, np.log(0.2 / 0.8))


def test_currency_bars_are_dated_by_the_day_that_ended():
    from src.fetch.daily_panel import PANEL, stamp
    x = pd.Series([1.0, 2.0], index=pd.to_datetime(["2026-05-04", "2026-05-05"]))
    assert list(stamp(x, "EURUSD=X").index) == list(pd.to_datetime(["2026-05-03", "2026-05-04"]))
    for s in PANEL:
        if s not in ("EURUSD=X", "GBPUSD=X", "JPY=X", "CAD=X", "NOK=X", "ILS=X"):
            assert stamp(x, s).equals(x), s
