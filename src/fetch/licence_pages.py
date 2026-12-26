"""Downloads the pages on which the licences of the cited works were read, so that they are in the manifest too."""
from __future__ import annotations

import requests
import yaml

from src.fetch.cache import ROOT, get

MORE = {
    "fed_board": "https://www.federalreserve.gov/disclaimer.htm",
    "bank_of_canada": "https://www.bankofcanada.ca/terms/",
    "stlouisfed": "https://www.stlouisfed.org/about-us/legal-information",
    "jmlr": "https://www.jmlr.org/author-info.html",
    "aea_caldara2022": "https://www.aeaweb.org/articles?id=10.1257/aer.20191823",
    "comtrack": "https://raw.githubusercontent.com/julesvntr/comtrack/dfdc0825c49b6f283809c8e22e8ce714bbeb04a9/LICENSE",
    "datasets_oil_prices": "https://raw.githubusercontent.com/datasets/oil-prices/main/README.md",
}

if __name__ == "__main__":
    pages = {k: v["page"] for k, v in yaml.safe_load((ROOT / "report/sources.yaml").read_text()).items() if "page" in v}
    for k, u in (pages | MORE).items():
        try:
            get(u, f"licences/{k}.html")
        except (requests.exceptions.HTTPError, RuntimeError) as e:
            print(k, e)
