"""Every cited work has a link, a row in SOURCES.md and, where a PDF was read, an entry in the download log."""
import hashlib
import re

import yaml

from src.fetch.cache import ROOT
from src.report.sources import bibliography, log, register, text

BIB, LOG, REG = bibliography(), log(), register()
SOURCES = (ROOT / "report/SOURCES.md").read_text()


def cited() -> set[str]:
    t = "".join(f.read_text() for f in (ROOT / "report").glob("sections/*.tex"))
    return {k.strip() for group in re.findall(r"\\cite\w*\*?(?:\[[^\]]*\])*\{([^}]*)\}", t) for k in group.split(",")}


def test_every_cited_work_has_a_link_and_a_row():
    assert len(cited()) > 20
    assert cited() == set(BIB) == set(REG)
    for k, b in BIB.items():
        assert re.match(r"https?://\S+$", b["url"] or ""), k
        row = [x for x in SOURCES.splitlines() if x.startswith(f"| {k} |")]
        assert len(row) == 1 and b["url"] in row[0] and (not b["doi"] or b["doi"] in row[0]), k


def test_links_and_hashes_are_those_of_the_log():
    for k, e in REG.items():
        if "file" not in e:
            assert "Abstract only" in e["version"], k
            continue
        r = LOG[f"data/raw/papers/{e['file']}"]
        assert re.sub(r"(arxiv\.org/pdf/[\d.]+)v\d+$", r"\1", BIB[k]["url"]) == r["url"], k
        assert r["sha256"] in SOURCES, k


def test_sources_file_is_current():
    assert SOURCES == text()


def test_committed_papers_are_the_files_that_were_read():
    kept = {k: e for k, e in REG.items() if e.get("in_repository")}
    assert {f.stem for f in (ROOT / "papers").glob("*.pdf")} == set(kept)
    for k, e in kept.items():
        assert "CC BY" in e["licence"] and "page" in e
        assert hashlib.sha256((ROOT / f"papers/{k}.pdf").read_bytes()).hexdigest() == LOG[f"data/raw/papers/{e['file']}"]["sha256"]


def test_every_tanker_estimate_has_a_logged_source():
    logged = {r["url"] for r in LOG.values()}
    for e in yaml.safe_load((ROOT / "config/dark_estimates.yaml").read_text()):
        assert e["source"].replace("arxiv.org/abs/", "arxiv.org/pdf/") in logged, e["source"]
