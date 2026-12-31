"""Not registered. What the timing audit's findings do to the results (docs/AUDIT.md). The registered results stay as they are.

1. Four changes of delivery month in Yahoo's Brent series that the registered jump rule misses. Found by comparing the
   hourly series with Yahoo's daily one, which stays on the front month until expiry.
2. Odds stamped t that were set at least three hours after t. The registered price is the first one in a 12-hour bucket,
   and 3-hour buckets show when that was.
3. A political index that does not jump when contracts enter or leave.
"""
from __future__ import annotations

import json
import os
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import pandas as pd

import src.analysis.common as common
import src.model.daily as daily
import src.model.steps as steps
from src.analysis.main import alone
from src.fetch.cache import ROOT
from src.fetch.polymarket import history
from src.gate.coverage import HI, LO, MIN_DAYS, contracts, panel

# Hour that ends at (UTC): false move. Typed in from the timing audit; no script here derives them. Each is close to Brent's move in that hour in excess
# of WTI (23 March, 25 August), of the February 2027 WTI contract (18 September) or of the February 2027 Brent contract (18 November).
MISSED = {"2026-03-23 13:00": 0.034, "2026-08-25 08:00": -0.017, "2026-09-18 08:00": -0.046, "2026-11-18 09:00": -0.030}
KEEP = ("theta1", "theta1_lo", "theta1_hi", "p1", "b2", "b2_lo", "b2_hi", "p2", "p2_calibrated", "steps", "steps_early", "steps_late", "rows")
_switches, _panel = steps.contract_switches, daily.panel


def switches(symbol="BZ_F", other="CL_F", size=steps.SWITCH, floor=0.0):
    j = _switches(symbol, other, size)
    if symbol != "BZ_F":
        return j
    e = pd.Series({pd.Timestamp(k, tz="UTC"): np.sign(v) * max(abs(v), floor) for k, v in MISSED.items()})
    return pd.concat([j, e]).sort_index()


def lateness() -> pd.DataFrame:
    """For each contract and 12-hour point: hours until the first 3-hour bucket with a price, and the last price before."""
    p, out = panel(), []
    for c in contracts():
        if c["arm"] == "excluded" or not c["eligible"]:
            continue
        s = pd.Series({pd.Timestamp(x["timestamp"], unit="s", tz="UTC"): x["price"]
                       for x in history(c["yes_token"], c["id"], 10800) if x["resolution_seconds"] == 10800}).sort_index()
        for t in p.t[p.id == c["id"]]:
            i = s.index.searchsorted(t)
            out.append((c["id"], t, (s.index[i] - t) / pd.Timedelta(hours=1) if i < len(s) else np.nan, s.iloc[i - 1] if i else np.nan))
    return pd.DataFrame(out, columns=["id", "t", "hours", "before"])


def known_panel(eligible_only=True, extra=False):
    """Late prices replaced by the last price that was known at the stamp."""
    p = _panel(eligible_only, extra).merge(LATE, on=["id", "t"], how="left")
    k = (p.hours >= 3) & p.before.notna()
    p.loc[k, "price"] = p.before[k]
    p["usable"] = p.price.between(LO, HI) & (p.days >= MIN_DAYS)
    return p.drop(columns=["hours", "before"])


def correct(late):
    global LATE
    LATE = late
    steps.contract_switches = switches
    daily.panel = known_panel


def main_test(late) -> dict:
    out = {}
    bad = set(zip(late.id[late.hours >= 3], late.t[late.hours >= 3]))

    def row(d, label):
        e = common.estimate(d.reset_index(drop=True))
        out[label] = {k: e[k] for k in KEEP} | {"yardstick": alone(d[d.pw == 0], False)["est"]}

    def on_time(d):
        s = common.oil_steps()
        t1 = d.step.map(s[s.r.notna()].reset_index(drop=True).t1)
        return ~np.array([(i, a) in bad or (i, b) in bad for i, a, b in zip(d.id, d.t0, t1)])

    d = common.sample()
    row(d, "registered")
    row(d[on_time(d)], "late_prices_dropped")
    steps.contract_switches = lambda *a, **k: switches(*a, **k, floor=0.021)      # above the threshold, so the step is dropped
    d = common.sample()
    row(d, "missed_changes_dropped")
    row(d[on_time(d)], "both")
    steps.contract_switches = _switches
    return out


def index_versions(d) -> dict:
    """The political index as published, without the days it rested on one contract, capped, and chained over the same contracts."""
    p = daily.panel()
    p = p[p.usable & (p.t.dt.hour == 0)].copy()
    q = 1 - np.exp(daily.HORIZON * np.log(1 - p.price) / p.days)
    w = p.assign(l=np.log(q / (1 - q))).pivot_table(index="t", columns="id", values="l").reindex(d.index)
    arm = p.drop_duplicates("id").set_index("id").arm
    out = {"published": d, "capped": d.assign(pol=d.pol.clip(-3.5, 3.5))}
    x = d.pol.where(~((d.index >= "2026-06-15") & (d.index <= "2026-06-19")))
    out["june_interpolated"] = d.assign(pol=x.interpolate())
    out["chained"] = d.assign(**{c: w[[i for i in w if arm[i] == a]].diff().mean(axis=1).fillna(0).cumsum() for c, a in (("pol", "political"), ("pw", "portwatch"))})
    return out


def favar_job(a):
    from src.analysis import favar
    version, name, fixed = a
    d, x, _ = favar.state_data()
    m = favar.model(index_versions(d)[version], x, 3, name)[0]
    return a, dict(prob=m["prob_h3"], pol=m["fevd_pol"]["median"][9], pw=m["fevd_pw"]["median"][9])


def forecast_job(a):
    from src.analysis import forecast
    return forecast.job(a)


if __name__ == "__main__":
    late = lateness()
    use = _panel()
    use = use[use.usable].merge(late, on=["id", "t"])
    d = daily.daily()
    top = d.pol.dropna()
    change = d.pol.ffill().diff().dropna() ** 2
    out = dict(registered=False, missed_changes=MISSED,
               late_prices=dict(points=len(use), late=int((use.hours >= 3).sum()), worst={f"{t:%Y-%m-%d %H:%M}": int(n) for t, n in use[use.hours >= 3].groupby("t").size().nlargest(2).items()}),
               political_index=dict(max=float(top.max()), day=f"{top.idxmax():%Y-%m-%d}", contracts=int(d.n_pol[top.idxmax()]), share_top5=float(change.nlargest(5).sum() / change.sum())),
               main=main_test(late))
    names = ("political first", "portwatch first")
    with ProcessPoolExecutor(8) as ex:
        out["index_versions"] = {f"{v}|{n}": r for (v, n, _), r in ex.map(favar_job, [(v, n, False) for v in ("published", "capped", "june_interpolated", "chained") for n in names])}
    from src.analysis import forecast
    jobs = [(t, m, s, True) for m in ("RandomForest", "HistGradientBoosting", "ElasticNet", "Ridge") for t in forecast.TARGETS for s in forecast.SETS]
    with ProcessPoolExecutor(9, initializer=correct, initargs=(late,)) as ex:
        out["favar_corrected"] = {n: r for (_, n, _), r in ex.map(favar_job, [("published", n, True) for n in names])}
        res = dict(ex.map(forecast_job, jobs))
    t = forecast.summarise(res, True)
    out["forecast_corrected"] = dict(table=[{k: r[k] for k in ("target", "model", "test_days", "rmse_bench", "r2_A", "r2_B", "r2_C")} | {q: {k: r[q][k] for k in ("cw_p", "cw_p_holm")} for q in ("B_vs_A", "C_vs_B")} for r in t])
    (ROOT / "results/after_timing.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
