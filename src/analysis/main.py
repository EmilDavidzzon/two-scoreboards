"""The primary analysis, run once after the preregistration: yardstick, H1, H2, responses by arm, matched version."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone

import numpy as np

from src.analysis.common import BLOCK, DRAWS, SEED, estimate, match, sample
from src.fetch.cache import ROOT
from src.gate.coverage import BREAK
from src.model.estimator import block_counts, grouped_bootstrap, interval, p_two_sided

OUT = ROOT / "results/main.json"


def alone(d, by_period: bool):
    """One arm without step effects."""
    steps, s = np.unique(d.step, return_inverse=True)
    w = 1 / np.bincount(s)[s]
    C = np.eye(d.id.nunique())[np.unique(d.id, return_inverse=True)[1]]
    r, l = d.r.to_numpy(), (d.t0 >= BREAK).to_numpy(float)
    X = np.column_stack(([r * (1 - l), r * l, l] if by_period else [r]) + [C])
    counts = block_counts(len(steps), DRAWS, BLOCK, np.random.default_rng(SEED))
    b, bs = grouped_bootstrap(X, d.dy.to_numpy(), w, s, counts)
    row = lambda j: dict(est=float(b[j]), lo=interval(b[j], bs[:, j])[0], hi=interval(b[j], bs[:, j])[1], p=p_two_sided(b[j], bs[:, j]))
    base = dict(steps=len(steps), rows=len(d))
    return base | (dict(early=row(0), late=row(1), steps_early=int(len(np.unique(d.step[l == 0]))), steps_late=int(len(np.unique(d.step[l == 1])))) if by_period else row(0))


def run(d) -> dict:
    out = {"yardstick": alone(d[d.pw == 0], False), "portwatch_alone": alone(d[d.pw == 1], False)}
    out["main"] = estimate(d)
    out["arms"] = {a: alone(d[d.arm == a], True) for a in ("political", "portwatch")}
    m, share = match(d)
    out["matched"] = estimate(m) | {"match_share": share}
    return out


if __name__ == "__main__":
    if OUT.exists() and "--bugfix" not in sys.argv:
        sys.exit("results/main.json exists. The primary analysis runs once; later runs are logged bug fixes (--bugfix).")
    sh = lambda *a: subprocess.run(a, capture_output=True, text=True, cwd=ROOT).stdout.strip()
    meta = dict(run_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                preregistration_sha256=hashlib.sha256((ROOT / "PREREGISTRATION.md").read_bytes()).hexdigest(),
                preregistration_commit=sh("git", "log", "--diff-filter=A", "--format=%H", "--", "PREREGISTRATION.md"),
                code_commit=sh("git", "rev-parse", "HEAD"), clean=not sh("git", "status", "--porcelain", "src", "config"))
    out = {"meta": meta} | run(sample())
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
