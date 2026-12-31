"""Not registered. The power of H2 against a complete loss of the PortWatch group's response, after Holm's correction for two tests.
`after_audit.py` gives it at the 5% level for H2 alone. Same samples and same seeds; the two differ by 0.1 points
at the 5% level because ties with the cut-off are counted in different ways. See docs/CRITIQUE.md."""
from __future__ import annotations

import json
import os
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np

from src.analysis.common import calibrated, holm, null_p
from src.fetch.cache import ROOT
from src.gate import power
from src.model.estimator import block_counts, fit

SIMS = 4000
LATE = -json.loads((ROOT / "results/main.json").read_text())["arms"]["political"]["late"]["est"]


def one(seed):
    """Both p-values after a complete loss from 1 August is added to a shuffled sample. The first lines are those of after_audit.py."""
    rng = np.random.default_rng([power.SEED, seed])
    D, pool = power.STATE
    n, b = len(pool), power.SHUFFLE_BLOCK
    p = np.roll(pool, -int(rng.integers(n)))
    r = np.concatenate([p[a:a + b] for a in rng.permutation(np.arange(0, n, b))])[:D.T]
    r = (r - r.mean()) / r.std()
    e, es = fit(D, r, D.d.dy.to_numpy()[:, None], block_counts(D.T, power.DRAWS, power.BLOCK, rng))
    th, ths = e[1, 0] + e[2, 0] * D.mean_late, es[:, 1, 0] + es[:, 2, 0] * D.mean_late
    k = power.DRAWS + 1
    p1 = (1 + (np.abs(ths - th) >= abs(th + LATE * D.mean_late)).sum()) / k
    p2 = (1 + (es[:, 2, 0] - e[2, 0] >= e[2, 0] + LATE).sum()) / k
    return p1, p2


def main():
    with ProcessPoolExecutor(int(os.environ.get("JOBS", "9")), initializer=power.init) as ex:
        R = np.array(list(ex.map(one, range(SIMS), chunksize=20)))
    null = null_p()
    c = np.array([calibrated(x, null) for x in R[:, 1]])
    h = np.array([holm([a, b])[1] for a, b in zip(R[:, 0], c)])
    out = dict(registered=False, sims=SIMS, drop=LATE, h2_power=float((c <= 0.05).mean()), h2_power_holm=float((h <= 0.05).mean()))
    (ROOT / "results/after_critique_power.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
