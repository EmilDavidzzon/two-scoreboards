"""The stricter reading of G3 told in GATE.md: steps that start and end on different contract months count as missing.

The second count adds the jumps that the timing audit found after the results (docs/AUDIT.md).
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src.analysis.after_timing import MISSED
from src.fetch.cache import ROOT
from src.gate.calendar import calendar, usable_counts
from src.gate.coverage import bars, panel
from src.model.steps import SWITCH, contract_switches

if __name__ == "__main__":
    c, b, j = usable_counts(panel(), calendar()), bars("BZ_F").index, contract_switches()
    c = c[(c.pw_start > 0) & (c.pol_start > 0)]
    ok = (c.t0.isin(b) & c.t1.isin(b)).to_numpy()
    jump = np.array([abs(j[(j.index > a) & (j.index <= e)].sum()) > SWITCH for a, e in zip(c.t0, c.t1)])
    late = [pd.Timestamp(k, tz="UTC") for k in MISSED]
    more = np.array([any(a < k <= e for k in late) for a, e in zip(c.t0, c.t1)])
    n = len(c)
    out = dict(steps=n, covered=int(ok.sum()), covered_share=float(ok.mean()), without_jumps=int((ok & ~jump).sum()), without_jumps_share=float((ok & ~jump).mean()),
               found_later=int((ok & ~jump & more).sum()), without_all=int((ok & ~jump & ~more).sum()), without_all_share=float((ok & ~jump & ~more).mean()))
    (ROOT / "results/gate/jumps_as_missing.json").write_text(json.dumps(out, indent=1))
    print(out)
