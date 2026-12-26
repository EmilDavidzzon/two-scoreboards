"""Select the contracts of the two arms (gate G2) and write config/contracts.yaml.

The arms follow section 3 of the build prompt. Prices are not used here, only titles, rules text and volume.
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import yaml

from src.fetch.cache import ROOT
from src.fetch.polymarket import search_all, yes_token

MIN_VOLUME = 100_000
PW_TITLE = re.compile(r"^strait of hormuz traffic returns to normal by", re.I)
POL_FAMILIES = {
    "peace_deal": re.compile(r"^us x iran permanent peace deal by", re.I),
    "nuclear_deal": re.compile(r"^us-iran nuclear deal by", re.I),
    "final_nuclear_deal": re.compile(r"^us-iran final nuclear deal by", re.I),
    "blockade_end": re.compile(r"^us announces end of iranian blockade by", re.I),
    "hormuz_agreement": re.compile(r"^us-iran hormuz agreement by", re.I),
}
# Only for the robustness version that widens the political arm.
EXTRA_FAMILIES = {
    "ceasefire": re.compile(r"^us x iran (effective )?ceasefire by", re.I),
    "conflict_ends": re.compile(r"^iran x israel/us conflict ends by", re.I),
}
SHIP_COUNT = re.compile(r"portwatch|transit calls|number of (ships|vessels|transits)|ship count|7-day moving average", re.I)
MONTHS = {m: i + 1 for i, m in enumerate("january february march april may june july august september october november december".split())}
ET = ZoneInfo("America/New_York")


def deadline(question: str, year: int) -> datetime:
    """Last moment of the deadline day in New York time, read from the question (endDate is wrong for some)."""
    m = re.search(r"by (?:end of )?(\w+)(?: (\d{1,2}))?(?:, (\d{4}))?\?", question, re.I)
    mon = MONTHS[m.group(1).lower()]
    y = int(m.group(3) or year)
    if m.group(2):
        d = datetime(y, mon, int(m.group(2)), tzinfo=ET)
    else:
        d = datetime(y + (mon == 12), mon % 12 + 1, 1, tzinfo=ET) - timedelta(days=1)
    return d.replace(hour=23, minute=59, second=59)


def build(families=POL_FAMILIES, with_portwatch: bool = True) -> list[dict]:
    rows = []
    for e in search_all().values():
        for m in e["markets"]:
            q, rules = m["question"].strip(), m.get("description") or ""
            vol = float(m.get("volumeNum") or 0)
            fam = next((k for k, p in families.items() if p.search(q)), None)
            pw = with_portwatch and bool(PW_TITLE.search(q))
            if not (fam or pw):
                continue
            named = "portwatch" in rules.lower()
            arm = "portwatch" if pw and named else "political" if fam and not SHIP_COUNT.search(rules) else "excluded"
            rows.append({
                "id": m["id"], "question": q, "arm": arm, "family": "traffic_normal" if pw else fam,
                "event_id": str(e["id"]), "slug": m["slug"], "yes_token": yes_token(m),
                "volume_usd": round(vol, 2), "eligible": bool(arm != "excluded" and vol >= MIN_VOLUME),
                "start": m.get("startDate"), "deadline_utc": deadline(q, int((m.get("startDate") or "2026")[:4]) if "2027" in q else 2026)
                .astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "closed": bool(m["closed"]), "outcome_prices": m.get("outcomePrices"),
                "names_portwatch": named, "names_ship_count": bool(SHIP_COUNT.search(rules)),
                "rules_sha256": hashlib.sha256(rules.encode()).hexdigest(),
            })
    return sorted(rows, key=lambda r: (r["arm"], r["family"], r["deadline_utc"], r["id"]))


if __name__ == "__main__":
    rows = build()
    extra = build(EXTRA_FAMILIES, with_portwatch=False)
    for name, r in (("contracts", rows), ("contracts_extra", extra)):
        (ROOT / "config" / f"{name}.yaml").write_text(
            "# Written by src/gate/contracts.py from the search results in the manifest.\n"
            + yaml.safe_dump(r, sort_keys=False, allow_unicode=True, width=1000))
    print("extra political", len(extra), "eligible", sum(x["eligible"] for x in extra))
    for arm in ("portwatch", "political", "excluded"):
        r = [x for x in rows if x["arm"] == arm]
        print(arm, len(r), "eligible", sum(x["eligible"] for x in r))
