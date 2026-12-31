"""Not registered. Numbers added after the critique of 31 December 2026: the gap before and after 1 August as separate estimates,
for Brent and for WTI, how the PortWatch group's weight is spread after 1 August, the main test with the steps around expiries kept and with
one control or one phase of the war left out at a time, and the size of one standard deviation of oil in the main test. See docs/CRITIQUE.md."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src.analysis.common import BLOCK, DRAWS, SEED, estimate, sample
from src.fetch.cache import ROOT
from src.gate.coverage import BREAK
from src.model import steps
from src.model.estimator import Design, block_counts, fit, interval


def gaps(d) -> dict:
    """Main equation, same bootstrap: b1 is the gap before the break, b1 + b2 the gap after it."""
    D = Design(d.assign(after=d.late))
    r = D.d.groupby("step").r.first().to_numpy()
    b, bs = fit(D, r, D.d.dy.to_numpy()[:, None], block_counts(D.T, DRAWS, BLOCK, np.random.default_rng(SEED)), [])
    out = {"steps": int(D.T)}
    for name, est, draws in (("before", b[1, 0], bs[:, 1, 0]), ("after", b[1, 0] + b[2, 0], bs[:, 1, 0] + bs[:, 2, 0])):
        lo, hi = interval(est, draws)
        out[name] = dict(est=float(est), lo=float(lo), hi=float(hi))
    return out


def portwatch_group(d) -> dict:
    d = Design(d.assign(after=d.late)).d          # only steps in which both groups have a contract
    p = d[d.pw == 1]
    early, late = set(p[p.t0 < BREAK].id), p[p.t0 >= BREAK].copy()
    late["w"] = 1 / late.groupby("step").id.transform("size")
    share = (late.groupby("id").w.sum() / late.w.sum()).sort_values(ascending=False)
    hours = d.groupby("step").first().pipe(lambda s: (s.t1 - s.t0).dt.total_seconds() / 3600)
    return dict(before=len(early), after=int(late.id.nunique()), both=len(early & set(late.id)), weight_after={str(k): round(float(v), 4) for k, v in share.items()},
                steps_after_with_one_contract=int((late.groupby("step").id.nunique() == 1).sum()), steps_longer_than_12_hours=int((hours > 12).sum()))


def expiry_steps_kept() -> dict:
    """The main test when steps around a futures expiry keep their return. Yahoo's series had usually moved to the next month before them."""
    dates, steps.ICE_EXPIRY = steps.ICE_EXPIRY, []
    try:
        return estimate(sample())
    finally:
        steps.ICE_EXPIRY = dates


def without_phase(d, start: str, end: str) -> dict:
    """The main test without the steps that start in one phase of the war."""
    return estimate(d[~((d.t0 >= pd.Timestamp(start, tz="UTC")) & (d.t0 < pd.Timestamp(end, tz="UTC")))].reset_index(drop=True))


def volatility(d) -> dict:
    """What one unit of return is worth in per cent, averaged over the steps of the main test."""
    s = Design(d.assign(after=d.late)).d.groupby("step").first()
    v = 100 * s.vol
    return dict(all=float(v.mean()), before=float(v[s.t0 < BREAK].mean()), after=float(v[s.t0 >= BREAK].mean()))


if __name__ == "__main__":
    d = sample()
    out = {"registered": False, "brent": gaps(d), "wti": gaps(sample("CL_F")), "portwatch_group": portwatch_group(d),
           "expiry_steps_kept": expiry_steps_kept(), "one_unit_of_return_per_cent": volatility(d),
           "without_one_control": {k: estimate(d.assign(**{z: 0.0})) for k, z in (("distance_from_even", "z_lo"), ("days_to_deadline", "z_days"), ("volume", "z_vol"))},
           "without_war_phase": {"pause_1_to_30_august": without_phase(d, "2026-08-01", "2026-08-31"), "strikes_8_july_to_1_august": without_phase(d, "2026-07-08", "2026-08-01")}}
    (ROOT / "results/after_critique.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
