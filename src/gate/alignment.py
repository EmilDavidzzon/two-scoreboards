"""G2 alignment: do 12-hour points equal the price at the start of the bucket?"""
import json
import time

import numpy as np
import pandas as pd
import yaml

from src.fetch.cache import ROOT
from src.fetch.polymarket import history

END = 1798308000  # 26 Dec 2026 18:00 UTC, fixed so the check can be repeated
START = END - 5 * 86400


def main():
    rows = []
    for c in yaml.safe_load((ROOT / "config/contracts.yaml").read_text()):
        if not c["eligible"] or c["closed"]:
            continue
        half = {x["timestamp"]: x["price"] for x in history(c["yes_token"], c["id"]) if x["resolution_seconds"]}
        one = history(c["yes_token"], c["id"], 60, START, END)
        s = pd.Series({x["timestamp"]: x["price"] for x in one if x["resolution_seconds"]}).sort_index()
        for t, p in half.items():
            if not START <= t <= END - 43200:
                continue
            at = s[(s.index >= t) & (s.index < t + 600)]
            before = s[(s.index < t) & (s.index >= t - 3600)]
            end = s[(s.index < t + 43200) & (s.index >= t + 43200 - 3600)]
            rows.append(dict(id=c["id"], q=c["question"], arm=c["arm"], t=t, p12=p,
                             start=at.iloc[0] if len(at) else np.nan,
                             lag=(at.index[0] - t) if len(at) else np.nan,
                             before=before.iloc[-1] if len(before) else np.nan,
                             end=end.iloc[-1] if len(end) else np.nan))
    d = pd.DataFrame(rows)
    d.to_csv(ROOT / "results/gate/alignment.csv", index=False)
    return d


if __name__ == "__main__":
    d = main()
    print(d.drop(columns="q").to_string())
    for k in ("start", "before", "end"):
        x = d.dropna(subset=[k])
        e = (x.p12 - x[k]).abs()
        u = x.p12.between(0.03, 0.97)
        print(k, "n", len(x), "within .01", round((e <= 0.01 + 1e-9).mean(), 4), "exact", round((e < 1e-9).mean(), 4),
              "| usable n", int(u.sum()), "within .01", round((e[u] <= 0.01 + 1e-9).mean(), 4), "exact", round((e[u] < 1e-9).mean(), 4))
