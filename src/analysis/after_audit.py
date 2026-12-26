"""Not registered. Answers to a hostile referee report by a separate Claude session (docs/AUDIT.md). Changes no registered test.

1. Power of H1 and H2 at any effect size, on the shuffled samples of gate G6. Adding a constant times r x PW (or
   r x PW x Late) to the odds moves the estimate and all its bootstrap draws by that constant, so one pass over the
   samples gives the whole power curve.
2. The gap after 1 August, b1 + b2.
3. Which political contracts make up the comparison group before and after 1 August.
"""
from __future__ import annotations

import json
import os
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np

from src.analysis.common import BLOCK, DRAWS, SEED, sample
from src.fetch.cache import ROOT
from src.gate import power
from src.model.estimator import Design, block_counts, fit, interval, p_two_sided

CUT = json.loads((ROOT / "results/gate/power.json").read_text())["h2_cutoff"]["0.05"]
SIMS = 4000


def one(seed):
    """Estimates without any added effect, and how far each must lie from zero to be significant."""
    rng = np.random.default_rng([power.SEED, seed])
    D, pool = power.STATE
    n, b = len(pool), power.SHUFFLE_BLOCK
    p = np.roll(pool, -int(rng.integers(n)))
    r = np.concatenate([p[a:a + b] for a in rng.permutation(np.arange(0, n, b))])[:D.T]
    r = (r - r.mean()) / r.std()
    e, es = fit(D, r, D.d.dy.to_numpy()[:, None], block_counts(D.T, power.DRAWS, power.BLOCK, rng))
    th, ths = e[1, 0] + e[2, 0] * D.mean_late, es[:, 1, 0] + es[:, 2, 0] * D.mean_late
    k = power.DRAWS + 1
    d1, d2 = np.sort(np.abs(ths - th)), np.sort(es[:, 2, 0] - e[2, 0])
    return th, d1[-int(np.ceil(0.05 * k)) + 1], d1[-int(np.ceil(0.025 * k)) + 1], e[2, 0], d2[-int(np.floor(CUT * k + 1e-9))]


def main():
    m = json.loads((ROOT / "results/main.json").read_text())
    with ProcessPoolExecutor(int(os.environ.get("JOBS", "9")), initializer=power.init) as ex:
        R = np.array(list(ex.map(one, range(SIMS), chunksize=20)))
    h1 = lambda g, c=1: float((np.abs(R[:, 0] + g) > R[:, c]).mean())
    h2 = lambda g: float((R[:, 3] + g > R[:, 4]).mean())
    fine = np.arange(0, 0.1201, 0.001)
    first = lambda fn: float(next(g for g in fine if fn(g) >= 0.8))
    late = -m["arms"]["political"]["late"]["est"]
    # a count that cuts the chance of payment to a quarter: price q*p instead of p, response times (1-p)/(1-q*p)
    q, p = 0.25, 0.25
    disc = -m["yardstick"]["est"] * (1 - (1 - p) / (1 - q * p))
    gap6 = json.loads((ROOT / "results/gate/power.json").read_text())["scenarios"]["gap 0.4 vs 0.2"]["h1_mean"]

    D = Design(sample())
    r = D.d.groupby("step").r.first().to_numpy()
    b, bs = fit(D, r, D.d.dy.to_numpy()[:, None], block_counts(D.T, DRAWS, BLOCK, np.random.default_rng(SEED)))
    g, gs = b[1, 0] + b[2, 0], bs[:, 1, 0] + bs[:, 2, 0]
    lo, hi = interval(g, gs)
    pol = D.d[D.d.pw == 0]
    fam = {k: pol[(pol.late > 0.5) == v].groupby("family").size().to_dict() for k, v in (("early", False), ("late", True))}
    n = D.d.groupby(["late", "pw", "step"]).id.nunique()
    out = dict(
        registered=False, sims=SIMS,
        curve=[dict(effect=round(float(x), 3), h1=h1(x), h2=h2(x)) for x in np.arange(0, 0.1001, 0.005)],
        h1_gap_80=first(h1), h2_drop_80=first(h2), h1_power_at_gate_gap_holm=h1(gap6, 2),
        full_loss=dict(drop=late, h2_power=h2(late)), discount=dict(q=q, p=p, gap=disc, h1_power=h1(disc)),
        late_gap=dict(est=float(g), lo=lo, hi=hi, p=p_two_sided(g, gs)), families=fam,
        contracts_per_step={("late" if a > 0.5 else "early") + ("_pw" if b > 0.5 else "_pol"): dict(mean=float(x.mean()), min=int(x.min()), max=int(x.max()))
                            for (a, b), x in n.groupby(level=[0, 1])})
    (ROOT / "results/after_audit.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "curve"}, indent=1))


if __name__ == "__main__":
    main()
