"""Daily closes for the FAVAR and forecasting panel (Yahoo). Brent is not in the panel."""
from __future__ import annotations

import pandas as pd

from src.fetch.yahoo import fetch

# symbol: (group, transformation). dlog = log change, diff = change in level.
PANEL = {
    "CL=F": ("energy", "dlog"), "HO=F": ("energy", "dlog"), "RB=F": ("energy", "dlog"), "NG=F": ("energy", "dlog"),
    "TTF=F": ("energy", "dlog"),
    "^OVX": ("volatility", "dlog"), "^VIX": ("volatility", "dlog"), "^GVZ": ("volatility", "dlog"),
    "^IRX": ("yields", "diff"), "^FVX": ("yields", "diff"), "^TNX": ("yields", "diff"), "^TYX": ("yields", "diff"),
    "EURUSD=X": ("currencies", "dlog"), "GBPUSD=X": ("currencies", "dlog"), "JPY=X": ("currencies", "dlog"),
    "CAD=X": ("currencies", "dlog"), "NOK=X": ("currencies", "dlog"), "INR=X": ("currencies", "dlog"),
    "CNY=X": ("currencies", "dlog"), "ILS=X": ("currencies", "dlog"),
    "GC=F": ("metals", "dlog"), "SI=F": ("metals", "dlog"), "HG=F": ("metals", "dlog"), "PL=F": ("metals", "dlog"),
    "^GSPC": ("equities", "dlog"), "^IXIC": ("equities", "dlog"), "^STOXX50E": ("equities", "dlog"), "^FTSE": ("equities", "dlog"),
    "^N225": ("equities", "dlog"), "^HSI": ("equities", "dlog"), "^BSESN": ("equities", "dlog"), "XLE": ("equities", "dlog"),
    "FRO": ("tankers", "dlog"), "DHT": ("tankers", "dlog"), "INSW": ("tankers", "dlog"), "TNK": ("tankers", "dlog"),
    "STNG": ("tankers", "dlog"),
}


# Yahoo's bar dated D holds the price at about 00:00 UTC of D for these, so it belongs to the end of the day before.
# The bars of INR and CNY match about 01:00 UTC. They keep their own date, because the price is not known at 00:00.
MIDNIGHT = ("EURUSD=X", "GBPUSD=X", "JPY=X", "CAD=X", "NOK=X", "ILS=X")


def stamp(x: pd.Series, symbol: str) -> pd.Series:
    """Date each price by the last day that was over when it was known."""
    return x.set_axis(x.index - pd.Timedelta(days=1)) if symbol in MIDNIGHT else x


def closes(start: str = "2025-01-01", end: str = "2026-12-25") -> pd.DataFrame:
    """Close by exchange-local calendar date, stamped as a plain date. Six currencies are moved, see MIDNIGHT."""
    out = {}
    for s in PANEL:
        d = fetch(s, "1d", start, end)
        x = d["adjclose" if "adjclose" in d else "close"].astype(float).copy()
        x.index = d.index.tz_convert(d.attrs["tz"]).normalize().tz_localize(None)
        out[s] = stamp(x[~x.index.duplicated(keep="last")].dropna(), s)
    return pd.DataFrame(out).sort_index()


if __name__ == "__main__":
    c = closes()
    w = c.loc["2026-03-09":"2026-11-25"]
    w = w[w.index.dayofweek < 5]
    print(len(w), "weekdays")
    print(pd.DataFrame({"missing": w.isna().sum(), "max_abs_dlog": (c.loc["2026-03-01":"2026-11-25"].ffill().pct_change().abs().max())}).round(3).to_string())
