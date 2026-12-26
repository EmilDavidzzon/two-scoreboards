"""G4: tankers seen by PortWatch divided by tankers implied by published estimates."""
import pandas as pd
import yaml

from src.fetch.cache import ROOT
from src.fetch.portwatch import daily


def table() -> pd.DataFrame:
    n = daily().set_index("date").n_tanker
    base = n["2025-02-28":"2026-02-27"].mean()
    e = pd.DataFrame(yaml.safe_load((ROOT / "config/dark_estimates.yaml").read_text()))
    e[["start", "end"]] = e[["start", "end"]].apply(pd.to_datetime)
    e["share"] = e.value / e.prewar
    e["estimated"] = e.share * base
    e["visible"] = [n[a:b].mean() for a, b in zip(e.start, e.end)]
    e["ratio"] = e.visible / e.estimated
    e["late"] = e.start >= "2026-08-01"
    e.attrs["base"] = base
    return e


if __name__ == "__main__":
    e = table()
    print("pre-war PortWatch tankers per day", round(e.attrs["base"], 2))
    print(e[["publisher", "start", "end", "share", "estimated", "visible", "ratio", "late"]].round(3).to_string())
    print(e.groupby("late").agg(n=("ratio", "size"), publishers=("publisher", "nunique"), mean=("ratio", "mean")).round(4), "publishers", e.publisher.nunique())
    m = e.groupby("late").ratio.mean()
    print("late / early", round(m[True] / m[False], 3))
    e.to_csv(ROOT / "results/gate/visibility.csv", index=False)
