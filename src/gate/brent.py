"""G3: share of the G2 steps with a Brent (or WTI) price at both ends, under several ways to pick the days."""
import json

import pandas as pd

from src.fetch.cache import ROOT
from src.gate.coverage import S0, S1, STEP, bars, panel, steps


def main():
    s = steps(panel())
    out = []
    for sym in ("BZ_F", "CL_F"):
        b = bars(sym)
        start = pd.Series(b.index - pd.Timedelta(hours=1))
        n = start.dt.date.value_counts()
        wk = {d for d in n.index if d.weekday() < 5}
        full = {d for d in wk if n[d] >= 12}
        every = set(n.index)
        grid = pd.date_range(S0, S1, freq="12h", inclusive="left")
        for use_lab, use in (("start usable", s.usable), ("both ends usable", s.usable & s.usable_end)):
            k = s[use].groupby(["t", "arm"]).size().unstack(fill_value=0).reindex(grid, fill_value=0)
            g = grid[(k.portwatch > 0) & (k.political > 0)]
            for lab, days, by_end in (("weekdays with any bar", wk, False), ("weekdays with 12+ bars", full, False),
                                      ("all days with any bar", every, False), ("weekdays with any bar, step dated by its end", wk, True)):
                q = [t for t in g if (t + STEP if by_end else t).date() in days]
                ok = [(t in b.index) and (t + STEP in b.index) for t in q]
                fri = [t.weekday() == 4 and t.hour == 12 for t in q]
                nf = [o for o, f in zip(ok, fri) if not f]
                out.append(dict(symbol=sym, odds_rule=use_lab, days=lab, steps=len(q), both_ends=sum(ok), share=sum(ok) / len(q),
                                friday_evening_steps=sum(fri), missing_other=len(q) - sum(ok) - sum(f and not o for f, o in zip(fri, ok)),
                                share_without_friday_evening=sum(nf) / len(nf)))
    d = pd.DataFrame(out)
    d.to_csv(ROOT / "results/gate/brent_coverage.csv", index=False)
    return d


if __name__ == "__main__":
    print(main().round(4).to_string())
