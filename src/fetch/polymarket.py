"""List contracts and download their price histories from Polymarket's public endpoints."""
from __future__ import annotations

import json
import re
from urllib.parse import urlencode

from src.fetch.cache import get

SEARCH = "https://gamma-api.polymarket.com/public-search"
HISTORY = "https://data-api.polymarket.com/v2/prices-history"
QUERIES = ["hormuz", "strait of hormuz ships", "iran ceasefire", "iran peace deal", "iran nuclear deal",
           "iran blockade", "iran agreement", "us iran"]


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def search_all(refresh: bool = False) -> dict:
    """All events returned by the eight queries, keyed by event id."""
    events = {}
    for q in QUERIES:
        for status in ("active", "closed"):
            page = 1
            while True:
                url = SEARCH + "?" + urlencode({"q": q, "limit_per_type": 50, "events_status": status,
                                                "keep_closed_markets": 1, "page": page})
                d = json.loads(get(url, f"polymarket/search/{slug(q)}_{status}_{page:02d}.json", refresh))
                for e in d.get("events") or []:
                    events.setdefault(str(e["id"]), {**e, "_queries": []})["_queries"].append(q)
                if not (d.get("pagination") or {}).get("hasMore") or not d.get("events"):
                    break
                page += 1
    return events


def yes_token(m: dict) -> str:
    out = json.loads(m["outcomes"])
    tok = json.loads(m["clobTokenIds"])
    assert len(out) == len(tok) == 2 and out[0].lower() == "yes", (m["question"], out)
    return tok[0]


def history(token: str, market_id: str, bucket: int = 43200, start: int | None = None, end: int | None = None,
            refresh: bool = False) -> list[dict]:
    p = {"token_id": token, "bucket_seconds": bucket}
    tag = ""
    if start is None:
        p["interval"] = "max"
    else:
        p["start"], p["end"] = start, end
        tag = f"_{start}_{end}"
    d = json.loads(get(HISTORY + "?" + urlencode(p), f"polymarket/prices/{market_id}_{bucket}{tag}.json", refresh))
    return d["data"]
