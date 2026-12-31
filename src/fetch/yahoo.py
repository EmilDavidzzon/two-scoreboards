"""Price bars from Yahoo's public chart endpoint. Raw bars stay in data/raw and are never committed."""
import json
from datetime import datetime, timezone
from urllib.parse import quote

import pandas as pd

from src.fetch.cache import get

URL = "https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1={a}&period2={b}&interval={i}&includePrePost=true"


def fetch(symbol: str, interval: str = "1h", start: str = "2026-02-01", end: str = "2026-12-26") -> pd.DataFrame:
    a, b = (int(datetime.fromisoformat(x).replace(tzinfo=timezone.utc).timestamp()) for x in (start, end))
    name = symbol.replace("=", "_").replace("^", "").replace(".", "_")
    body = get(URL.format(s=quote(symbol), a=a, b=b, i=interval), f"yahoo/{name}_{interval}.json", pause=0.5)
    d = json.loads(body)["chart"]["result"][0]
    q = d["indicators"]["quote"][0]
    df = pd.DataFrame(q, index=pd.to_datetime(d["timestamp"], unit="s", utc=True))
    if "adjclose" in d["indicators"]:
        df["adjclose"] = d["indicators"]["adjclose"][0]["adjclose"]
    df.attrs["tz"] = d["meta"]["exchangeTimezoneName"]
    return df


if __name__ == "__main__":
    for s in ("BZ=F", "CL=F", "BZG27.NYM", "BZH27.NYM", "CLG27.NYM", "CLH27.NYM"):
        d = fetch(s)
        print(s, len(d), int(d.close.notna().sum()), d.index[0], d.index[-1])
