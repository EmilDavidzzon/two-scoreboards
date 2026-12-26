"""Raw downloads: every file is stored once and logged with URL, time, size and SHA-256."""
from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "manifest.jsonl"
HEADERS = {"User-Agent": "research-script/1.0"}


def _log(path: Path, url: str, body: bytes) -> None:
    row = {
        "file": str(path.relative_to(ROOT)),
        "url": url,
        "retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with MANIFEST.open("a") as f:
        f.write(json.dumps(row) + "\n")


def get(url: str, name: str, refresh: bool = False, tries: int = 6, pause: float = 0.12) -> bytes:
    """Return the body of `url`, from data/raw/<name> if it is already there."""
    path = RAW / name
    if path.exists() and not refresh:
        return path.read_bytes()
    err = None
    for k in range(tries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=60)
            if r.status_code == 429 or r.status_code >= 500:
                wait = float(r.headers.get("Retry-After", 2 ** k))
                err = f"HTTP {r.status_code}"
                time.sleep(min(wait, 120))
                continue
            r.raise_for_status()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(r.content)
            _log(path, url, r.content)
            time.sleep(pause)
            return r.content
        except requests.exceptions.HTTPError:
            raise
        except requests.exceptions.RequestException as e:
            err = repr(e)
            time.sleep(2 ** k)
    raise RuntimeError(f"{url}: {err}")
