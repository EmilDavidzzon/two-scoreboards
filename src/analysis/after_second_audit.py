"""Not registered, and done after the results. Answers to the second audit (docs/SECOND_AUDIT.md). Changes no registered estimate.

1. The main test without the cap on odds changes, with and without the one step that moves it most. The step was picked after
   seeing the results.
2. The main test without each family of political contracts in turn, and without the controls. The cap is the one of the full sample.
3. The political group's response after 1 August without the blockade contracts.
4. What PortWatch saw when Kpler's oil volumes replace its tanker crossings, and against the oil volumes of Table B.6 in Veetil and
   Vemmarath for May to 15 August.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import yaml

from src.analysis.common import estimate, sample
from src.analysis.main import alone
from src.fetch.cache import ROOT
from src.fetch.portwatch import daily
from src.gate.visibility import table
from src.model.estimator import Z

KEEP = ("theta1", "theta1_lo", "theta1_hi", "p1", "b2", "b2_lo", "b2_hi", "p2", "p2_calibrated", "steps", "rows")
STEP = pd.Timestamp("2026-06-12 12:00", tz="UTC")


def volumes() -> dict:
    """The registered table with Kpler's volumes for October and November, and the months of Table B.6 that it does not have."""
    q, e = yaml.safe_load((ROOT / "config/other_volumes.yaml").read_text()), table()
    v = e.copy()
    k = {pd.Timestamp(x["start"]): x["value"] / x["prewar"] for x in q["kpler"]}
    m = (v.kind == "transits") & (v.publisher == "Kpler")
    assert set(v.start[m]) == set(k) and list(v.end[m]) == [pd.Timestamp(x["end"]) for x in q["kpler"]]
    v.loc[m, "share"] = v.start[m].map(k)
    v["ratio"] = v.visible / (v.share * e.attrs["base"])
    n = daily().set_index("date").n_tanker
    months = []
    for x in q["veetil"]:
        a, b = pd.Timestamp(x["start"]), pd.Timestamp(x["end"])
        s = x["value"] / x["prewar"]
        months.append(dict(start=f"{a:%Y-%m-%d}", end=f"{b:%Y-%m-%d}", share=s, visible=float(n[a:b].mean()), ratio=float(n[a:b].mean() / (s * e.attrs["base"]))))
    return dict(registered_late=float(e.ratio[e.late].mean()), with_volumes_late=float(v.ratio[v.late].mean()), early=float(e.ratio[~e.late].mean()),
                kpler=[dict(start=f"{a:%Y-%m-%d}", crossings=float(c), volume=float(s), ratio=float(r)) for a, c, s, r in zip(v.start[m], e.share[m], v.share[m], v.ratio[m])],
                table_b6=months)


def main():
    d = sample()
    lo = lambda x: np.log(x / (1 - x))
    raw = d.assign(dy=lo(d.price1) - lo(d.price))
    keep = lambda x: {a: x[a] for a in KEEP}
    assert (d.t0 == STEP).any()
    out = {"registered": False}
    out["uncapped"] = keep(estimate(raw))
    out["uncapped_without_step"] = keep(estimate(raw[raw.t0 != STEP].reset_index(drop=True))) | {"step": "2026-06-12 12:00 to 2026-06-15 00:00 UTC"}
    out["main"] = keep(estimate(d))
    out["without_family"] = {f: keep(estimate(d[d.family != f].reset_index(drop=True))) | {"contracts": int(d[d.family == f].id.nunique())}
                             for f in sorted(d.family[d.pw == 0].unique())}
    out["without_controls"] = keep(estimate(d.assign(**{z: 0.0 for z in Z})))
    pol = d[d.pw == 0]
    out["political_late"] = alone(pol, True)["late"]
    out["political_late_without_blockade"] = alone(pol[pol.family != "blockade_end"].reset_index(drop=True), True)["late"]
    out["visibility"] = volumes()
    (ROOT / "results/after_second_audit.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
