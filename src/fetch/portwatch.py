"""Daily transit calls through the Strait of Hormuz from the IMF PortWatch ArcGIS service."""
import json
from urllib.parse import urlencode

import pandas as pd

from src.fetch.cache import get

BASE = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Chokepoints_Data/FeatureServer/0/query"


def daily() -> pd.DataFrame:
    rows, off = [], 0
    while True:
        q = urlencode({"where": "portname='Strait of Hormuz'", "outFields": "*", "orderByFields": "date", "resultOffset": off,
                       "resultRecordCount": 1000, "returnGeometry": "false", "f": "json"})
        d = json.loads(get(f"{BASE}?{q}", f"portwatch/hormuz_{off:05d}.json"))
        if "features" not in d:
            raise RuntimeError(d)
        rows += [f["attributes"] for f in d["features"]]
        if len(d["features"]) < 1000 and not d.get("exceededTransferLimit"):
            break
        off += len(d["features"])
    df = pd.DataFrame(rows)
    raw = df["date"]
    df["date"] = pd.to_datetime(raw, unit="ms") if pd.api.types.is_numeric_dtype(raw) else pd.to_datetime(raw)
    return df.sort_values("date").reset_index(drop=True)


if __name__ == "__main__":
    d = daily()
    print(d.columns.tolist(), len(d), d.date.min(), d.date.max(), d.date.duplicated().sum())
    m = d.set_index("date")
    print(m[["n_tanker", "n_total"]].resample("MS").mean()["2025-01":].round(2))
    print("year before 28 Feb 2026:", m.loc["2025-02-28":"2026-02-27", "n_tanker"].agg(["mean", "size"]).to_dict())
