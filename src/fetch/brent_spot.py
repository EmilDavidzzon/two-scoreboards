"""Dated Brent spot price from the EIA, through the openly licensed datasets/oil-prices repository. Used in charts only."""
import io

import pandas as pd

from src.fetch.cache import get

URL = "https://raw.githubusercontent.com/datasets/oil-prices/main/data/brent-daily.csv"


def spot() -> pd.Series:
    d = pd.read_csv(io.BytesIO(get(URL, "eia/brent-daily.csv")), parse_dates=["Date"])
    return d.set_index("Date").Price
