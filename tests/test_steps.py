"""The code that builds the steps, on made-up prices: time stamps, look-ahead, jumps, the odds window and the daily data."""
import json

import numpy as np
import pandas as pd
import pytest

from src.gate import coverage
from src.gate.contracts import deadline
from src.model import daily, steps

UTC = dict(tz="UTC")


@pytest.fixture
def hourly(monkeypatch):
    """Two random walks with a price every hour, closed from Friday 22:00 to Sunday 22:00."""
    t = pd.date_range("2026-02-02 01:00", "2026-11-26", freq="h", **UTC)
    t = t[~(((t.day_of_week == 4) & (t.hour > 22)) | (t.day_of_week == 5) | ((t.day_of_week == 6) & (t.hour < 23)))]
    g = np.random.default_rng(0)
    p = {s: pd.Series(80 * np.exp(np.cumsum(0.001 * g.standard_normal(len(t)))), t) for s in ("BZ_F", "CL_F")}
    monkeypatch.setattr(steps, "bars", lambda s: p[s])
    return p


def test_an_hourly_bar_is_stamped_with_its_end(tmp_path, monkeypatch):
    x = {"timestamp": [int(pd.Timestamp("2026-05-04 23:00", **UTC).timestamp())], "indicators": {"quote": [{"close": [80.0]}]}}
    (tmp_path / "yahoo").mkdir()
    (tmp_path / "yahoo/X_1h.json").write_text(json.dumps({"chart": {"result": [x]}}))
    monkeypatch.setattr(coverage, "RAW", tmp_path)
    assert coverage.bars("X").index[0] == pd.Timestamp("2026-05-05 00:00", **UTC)


def test_returns_weekends_and_past_volatility(hourly):
    a, b = steps.oil_steps(full=True), hourly["BZ_F"]
    assert np.allclose(a.ret, np.log(b[a.t1].to_numpy() / b[a.t0].to_numpy()))
    friday = a[(a.t0.dt.day_of_week == 4) & (a.t0.dt.hour == 12)]
    assert ((friday.t1 - friday.t0) == pd.Timedelta(hours=60)).all()
    cut = pd.Timestamp("2026-06-10 00:00", **UTC)
    b[b.index > cut] *= np.exp(np.linspace(0, 1, (b.index > cut).sum()))        # a different future
    c = steps.oil_steps(full=True)
    assert np.allclose(a.vol[a.t0 <= cut], c.vol[a.t0 <= cut])
    assert not np.isclose(a.vol[a.t0 > cut].iloc[-1], c.vol[a.t0 > cut].iloc[-1])


def test_a_jump_that_wti_does_not_share_removes_the_return(hourly):
    h = pd.Timestamp("2026-06-10 08:00", **UTC)
    hourly["BZ_F"][hourly["BZ_F"].index >= h] *= np.exp(-0.05)
    s = steps.oil_steps().set_index("t0")
    k = pd.Timestamp("2026-06-10 00:00", **UTC)
    assert s.switch.sum() == 1 and s.switch[k] and np.isnan(s.r[k])
    assert abs(s.ret[k]) > 0.03 and abs(s.ret_adj[k]) < 0.02


def test_the_odds_change_covers_the_step_and_rises_with_the_price():
    t = pd.to_datetime(["2026-07-31 12:00", "2026-08-03 00:00", "2026-08-03 12:00"], utc=True)
    p = pd.DataFrame(dict(id="1", arm="portwatch", family="x", t=t, price=[0.4, 0.5, 0.6], days=[30.0, 27.5, 27.0], usable=True))
    d = steps.odds_panel(p, pd.DataFrame(dict(t0=t[:-1], t1=t[1:])), {"1": 1e6})
    lo = np.log([0.4 / 0.6, 1, 0.6 / 0.4])
    assert np.allclose(d.dy, np.diff(lo), atol=0.01) and list(d.late) == [0, 1]


def test_the_market_panel_stops_at_the_day_before(monkeypatch):
    days = pd.date_range("2026-05-01", "2026-05-15", freq="B")
    monkeypatch.setattr(daily, "closes", lambda: pd.DataFrame({s: np.exp(np.arange(len(days)) ** 2 / 100.0) for s in daily.PANEL}, days))
    x = daily.market_panel(pd.DatetimeIndex(["2026-05-07", "2026-05-08"], **UTC))
    assert np.allclose(x["CL=F"], [2 * 3 - 1, 2 * 4 - 1])        # closes of 6 and 7 May are numbers 3 and 4


def test_targets_are_the_next_one_and_five_days(monkeypatch):
    i = pd.date_range("2026-05-04", periods=12, freq="B", **UTC)
    monkeypatch.setattr(daily, "brent_daily", lambda full=False: pd.DataFrame({"ret_adj": np.arange(12) / 100.0}, i))
    y = daily.targets(i)
    assert np.isclose(y.r1.iloc[0], 1) and np.isclose(y.r5.iloc[0], 1 + 2 + 3 + 4 + 5) and y.r5.iloc[-5:].isna().all()


def test_deadlines_are_the_end_of_the_day_in_new_york():
    q = "US x Iran permanent peace deal by {}?"
    assert deadline(q.format("June 30"), 2026).isoformat() == "2026-06-30T23:59:59-04:00"
    assert deadline(q.format("end of February"), 2027).isoformat() == "2027-02-28T23:59:59-05:00"
