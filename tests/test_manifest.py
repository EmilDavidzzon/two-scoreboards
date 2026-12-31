"""Every raw file is logged with address, time, size and hash, and nothing that may not be shared is in the repository."""
import hashlib
import json
import re
import subprocess

import pytest

from src.fetch.cache import ROOT
from src.report.sources import register

M = [json.loads(x) for x in (ROOT / "data/manifest.jsonl").read_text().splitlines()]


def test_entries_are_complete():
    assert len(M) > 100
    for m in M:
        assert re.match("https?://", m["url"]) and re.fullmatch(r"[0-9a-f]{64}", m["sha256"]) and m["bytes"] >= 0 and m["retrieved_utc"].startswith("2026-")


def test_raw_files_match_when_present():
    latest = {m["file"]: m for m in M}
    for n, m in latest.items():
        f = ROOT / n
        if f.exists():
            assert hashlib.sha256(f.read_bytes()).hexdigest() == m["sha256"], n


@pytest.mark.skipif(not (ROOT / ".git").exists(), reason="needs a git clone")
def test_nothing_forbidden_is_tracked():
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    assert not [f for f in files if f.startswith(("data/raw", "report/refs_notes")) or f.endswith(".env")]
    allowed = {f"papers/{k}.pdf" for k, e in register().items() if e.get("in_repository")}
    assert {f for f in files if f.startswith("papers/")} <= allowed
    pdf = {f for f in files if f.endswith(".pdf")}
    assert all(f in {"report/report.pdf", "site/report.pdf"} | allowed or f.startswith("report/generated/") for f in pdf)
