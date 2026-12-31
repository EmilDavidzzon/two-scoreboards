"""G6: can the H1 and H2 tests detect an effect of the stated size?

Real odds panel and calendar, Brent returns shuffled in blocks. The real order of returns never meets the odds.
"""
from __future__ import annotations

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import yaml

from src.fetch.cache import ROOT
from src.gate.coverage import panel
from src.model.estimator import Design, block_counts, fit, h1_h2
from src.model.steps import oil_steps, odds_panel

SEED, DRAWS, BLOCK, SHUFFLE_BLOCK = 20261226, 1999, 10, 10
BOTH = "--start-only" not in sys.argv


def setup():
    s = oil_steps()
    vol = {c["id"]: c["volume_usd"] for c in yaml.safe_load((ROOT / "config/contracts.yaml").read_text())}
    s_ok = s[s.r.notna()].reset_index(drop=True)
    D = Design(odds_panel(panel(), s_ok, vol, both_ends=BOTH))
    pool = s_ok.r.to_numpy()          # returns only as a pool of values to shuffle
    return D, pool


def beta_for(rho, idx):
    """Slope on a unit-variance return that gives the arm index a correlation of -rho with it."""
    return -rho / np.sqrt(1 - rho ** 2) * idx.std()


def arm_index(D, arm):
    m = D.pw == arm
    return np.bincount(D.s[m], D.w[m] * D.d.dy.to_numpy()[m], minlength=D.T)


def one(seed):
    rng = np.random.default_rng([SEED, seed])
    D, pool = STATE
    n = len(pool)
    p = np.roll(pool, -int(rng.integers(n)))                       # random phase, then the blocks in random order
    r = np.concatenate([p[a:a + SHUFFLE_BLOCK] for a in rng.permutation(np.arange(0, n, SHUFFLE_BLOCK))])[:D.T]
    r = (r - r.mean()) / r.std()
    late = D.late_t
    ip, iw = arm_index(D, 0), arm_index(D, 1)
    e, l = late < 0.5, late >= 0.5
    ri = r[D.s]
    y0 = D.d.dy.to_numpy()
    pol = (D.pw == 0) * ri
    bp4 = beta_for(0.4, ip)
    Y = np.column_stack([
        y0 + bp4 * pol + beta_for(0.2, iw) * D.pw * ri,                                             # gap
        y0 + bp4 * ri,                                                                             # no gap
        y0,                                                                                        # no effect at all
        y0 + bp4 * pol + np.where(D.late > 0.5, beta_for(0.1, iw[l]), beta_for(0.4, iw[e])) * D.pw * ri,   # H2 drop
        y0 + bp4 * pol + beta_for(0.4, iw) * D.pw * ri,                                            # both 0.4
    ])
    b, bs = fit(D, r, Y, block_counts(D.T, DRAWS, BLOCK, rng))
    th1, p1, b2, p2 = h1_h2(b, bs, D.mean_late)
    return np.r_[th1, p1, b2, p2]


def init():
    global STATE
    STATE = setup()


if __name__ == "__main__":
    n = next((int(a) for a in sys.argv[1:] if a.isdigit()), 4000)
    init()
    D, pool = STATE
    ip, iw = arm_index(D, 0), arm_index(D, 1)
    l = D.late_t > 0.5
    info = dict(steps=D.T, early=int((~l).sum()), late=int(l.sum()), rows=D.n, contracts=int(D.C.shape[1]), both_ends=BOTH,
                sd_pol=ip.std(), sd_pw=iw.std(), sd_pw_early=iw[~l].std(), sd_pw_late=iw[l].std(),
                beta_pol=beta_for(.4, ip), beta_pw=beta_for(.2, iw), corr_arms=np.corrcoef(ip, iw)[0, 1])
    np.set_printoptions(precision=4)
    print({k: round(v, 4) if isinstance(v, float) else v for k, v in info.items()}, flush=True)
    with ProcessPoolExecutor(int(os.environ.get("JOBS", "6")), initializer=init) as ex:
        R = np.array(list(ex.map(one, range(n), chunksize=5)))
    k, half = 5, n // 2
    # H2 cut-off: the 5% point of the H2 p-values with no injected gap, from the first half of the samples.
    # Power and false alarms with it come from the second half.
    null = np.sort(R[:half, 3 * k + 1])
    cut = {f"{a}": float(np.quantile(null, a)) for a in (0.05, 0.025)}
    names = ["gap 0.4 vs 0.2", "no gap", "no effect", "PortWatch 0.4 to 0.1", "both 0.4"]
    out = dict(info={a: float(b) for a, b in info.items()}, sims=n, draws=DRAWS,
               h2_cutoff=cut, h2_cutoff_samples=half, h2_null_p=[round(float(x), 4) for x in null], scenarios={})
    for j, nm in enumerate(names):
        out["scenarios"][nm] = dict(h1_mean=R[:, j].mean(), h1_sd=R[:, j].std(), h1_reject=(R[:, k + j] < .05).mean(),
                                    h2_mean=R[:, 2 * k + j].mean(), h2_sd=R[:, 2 * k + j].std(), h2_reject=(R[:, 3 * k + j] < .05).mean(),
                                    h2_reject_calibrated=(R[half:, 3 * k + j] <= cut["0.05"]).mean())
        print("H2 cut-off", cut) if j == 0 else None
        print(nm, {a: round(float(b), 4) for a, b in out["scenarios"][nm].items()})
    out["scenarios"] = {a: {c: float(v) for c, v in b.items()} for a, b in out["scenarios"].items()}
    (ROOT / f"results/gate/power{'' if BOTH else '_start_only'}.json").write_text(json.dumps(out, indent=1))
