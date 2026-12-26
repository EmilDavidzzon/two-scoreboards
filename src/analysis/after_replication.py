"""Not registered. Two sensitivity points raised by the independent recalculation (docs/AUDIT.md), with this project's code.

1. The main test without winsorising the odds changes.
2. The main test without prices stamped before the contract's listed start, which are later prices in the same bucket.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import yaml

from src.analysis.common import estimate, sample
from src.analysis.main import alone
from src.fetch.cache import ROOT

KEEP = ("theta1", "theta1_lo", "theta1_hi", "p1", "b2", "b2_lo", "b2_hi", "p2", "p2_calibrated", "steps", "rows")


def main():
    d = sample()
    lo = lambda x: np.log(x / (1 - x))
    raw = d.assign(dy=lo(d.price1) - lo(d.price))
    start = {str(c["id"]): pd.Timestamp(c["start"]) for c in yaml.safe_load((ROOT / "config/contracts.yaml").read_text())}
    early = d.t0 < d.id.astype(str).map(start)
    late = d.t0 >= pd.Timestamp("2026-08-01", tz="UTC")
    zero = (raw.dy == 0)
    out = {"registered": False}
    for k, x in (("not_winsorised", raw), ("after_listed_start", d[~early])):
        e = estimate(x)
        out[k] = {a: e[a] for a in KEEP} | {"yardstick": alone(x[x.pw == 0], False)["est"]}
    out["prices_before_start"] = dict(rows=int(early.sum()), contracts=int(d[early].id.nunique()))
    out["share_unchanged"] = {f"{a}_{q}": float(zero[(d.arm == a) & (late == v)].mean()) for a in ("political", "portwatch") for q, v in (("early", False), ("late", True))}
    used = d.groupby("t0").pw.transform("nunique") == 2                     # the main test drops steps with only one group
    assert int(used.sum()) == out["not_winsorised"]["rows"]
    out["winsorised_rows"] = int((np.abs(raw.dy - d.dy)[used] > 1e-12).sum())
    (ROOT / "results/after_replication.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
