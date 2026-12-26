"""Writes report/SOURCES.md from the bibliography, report/sources.yaml and the download log."""
from __future__ import annotations

import json
import re

import yaml

from src.fetch.cache import ROOT

HEAD = """# Sources of the paper

The paper cites {n} works. Of these, {read} were read in the version named here. For {abstract} only the abstract was read, and the reference list says so. What each work is used for, with page numbers, is in [citation_audit.md](citation_audit.md). Datasets and tanker estimates are in [DATA_TERMS.md](../docs/DATA_TERMS.md) and [dark_estimates.yaml](../config/dark_estimates.yaml).

Links, download times and hashes come from [data/manifest.jsonl](../data/manifest.jsonl), which logs every download. Every PDF link below was opened again on 26 December 2026 and gave a file with the same SHA-256. The licence column says what the file or its download page states, in a plain reading by a non-lawyer. A PDF is in this repository only if that licence clearly allows redistribution.

This file is written by `src/report/sources.py`.

| Key | Title | Version read | Link | Downloaded (UTC) | SHA-256 | Licence as stated | PDF in the repository |
|---|---|---|---|---|---|---|---|
"""

TAIL = """
## What is missing in the log

- **{abstract}:** the page with the abstract was not logged when it was read. A copy was logged afterwards, at {late}. No PDF was opened, so there is no hash of one.
- **arXiv papers:** the log has the address without a version number. The version is the one stamped on the first page of the PDF. The address with the version number gives the same file.
- **Licence pages:** the pages in the licence column are logged under `data/raw/licences/`, with five exceptions. The Bank of Canada's paper page and terms, the St. Louis Fed's legal page, the archive page for clarkmccracken2012 and the research database record for diebold1991 were read on 26 December 2026, but refused or timed out when the logging script asked for them.

## PDFs in this repository

{kept}

These files are unchanged and keep their own licence. The MIT licence of this repository does not cover them.

## Links of cited works that did not open

Tried on 26 December 2026 with a script and in a browser. All four are DOI links. The registry's record for each has the title and authors of the cited work, and the PDF or abstract that was read opens at the link in the table.

{dead}

## Not read and not cited

No open copy of these works could be opened. The paper does not cite them. Titles and DOIs are from Crossref unless something else is said. The DOI links of Kilian (2009) and Politis and Romano (1994) opened in a browser on 26 December 2026. The other five were refused there by ScienceDirect, the NBER, the IMF and SSRN, so they are given as Crossref has them.

{unread}

## Downloaded and not cited

{other}

Works seen only as abstracts or web pages during the search for earlier work are in [SEARCH_LOG.md](../docs/SEARCH_LOG.md).
"""

DEAD = {
    "alonsoalvarez2026": "the repository of the Banco de España answered with an error (400 and 504). The DOI is printed in the PDF that was read",
    "baing2002": "Wiley shows a check against bots, which was not attempted",
    "fernandezvillaverde2025": "the DOI leads to the NBER's PDF, which answered 403. The NBER's [page for the paper](https://www.nber.org/papers/w33486) opens",
    "wang2026": "ScienceDirect refused the browser with 403. The RePEc page with the abstract opens and gives the same DOI",
}

UNREAD = (
    ("Kilian (2009)", "Not All Oil Price Shocks Are Alike: Disentangling Demand and Supply Shocks in the Crude Oil Market", "10.1257/aer.99.3.1053"),
    ("Manski (2006)", "Interpreting the predictions of prediction markets", "10.1016/j.econlet.2006.01.004"),
    ("Politis and Romano (1994)", "The Stationary Bootstrap", "10.1080/01621459.1994.10476870"),
    ("Diebold and Mariano (1995)", "Comparing Predictive Accuracy. The record found is that of the NBER version of 1994. The paper cites the discussion paper of 1991 instead (diebold1991)", "10.3386/t0169"),
    ("Harvey, Leybourne and Newbold (1997)", "Testing the equality of prediction mean squared errors. The correction is cited from harvey2017, which restates it", "10.1016/s0169-2070(96)00719-4"),
    ("Arslanalp, Koepke and Verschuur (2021)", "Tracking Trade from Space: An Application to Pacific Island Countries", "10.5089/9781513593531.001"),
    ("IMF Working Paper 2026/218", "Fear and Shortages: Identifying Geopolitical Risk and Supply Disruptions in Energy Markets. The title is from the project's instructions. No record was found in Crossref", None),
    ("Ng, Peng, Tao and Zhou (2026)", "Price Discovery and Trading in Modern Prediction Markets. Crossref dates the record to 2025", "10.2139/ssrn.5331995"),
)


OTHER = """Alternative copies, papers that were not used, and two addresses that returned a small page of 1 to 3 kB and no PDF (`swz2011_iza_1.pdf` and `politis2003.pdf`):

"""


def bibliography() -> dict[str, dict[str, str]]:
    """Key, title, url and doi of each entry. Every entry is one line."""
    out = {}
    for line in (ROOT / "report/references.bib").read_text().splitlines():
        if m := re.match(r"@\w+\{(\w+),", line):
            field = lambda n: (re.search(rf", {n}=\{{(.*?)\}}(?:, \w+=\{{|\}}$)", line) or [None, None])[1]
            title = re.sub(r"[{}]", "", field("title"))
            names = [" ".join(reversed(a.split(", ", 1))) for a in re.sub(r"[{}]", "", field("author")).split(" and ")]
            out[m[1]] = dict(title=title, authors=" and ".join(names), url=field("url"), doi=field("doi"))
    return out


def log() -> dict[str, dict]:
    """The latest entry of every file in the manifest."""
    return {r["file"]: r for r in map(json.loads, (ROOT / "data/manifest.jsonl").read_text().splitlines())}


def register() -> dict[str, dict]:
    return yaml.safe_load((ROOT / "report/sources.yaml").read_text())


def text() -> str:
    bib, m, reg = bibliography(), log(), register()
    rows, kept = [], []
    for k, b in bib.items():
        e = reg[k]
        doi = f" · [doi](https://doi.org/{b['doi']})" if b["doi"] else ""
        licence = e["licence"] + (f" ([page]({e['page']}))" if "page" in e and "file" in e else "")
        if "file" in e:
            r = m[f"data/raw/papers/{e['file']}"]
            link, when, sha = f"[PDF]({b['url']})", r["retrieved_utc"].replace("T", " ").rstrip("Z"), f"`{r['sha256']}`"
        else:
            link, when, sha = f"[abstract]({b['url']})", "no PDF opened", "none"
        here = f"[yes](../papers/{k}.pdf)" if e.get("in_repository") else "no"
        rows.append(f"| {k} | {b['title']} | {e['version']} | {link}{doi} | {when} | {sha} | {licence} | {here} |")
        if e.get("in_repository"):
            kept.append(f"- [papers/{k}.pdf](../papers/{k}.pdf): {b['authors']}, \"{b['title']}\". {e['licence']}.")
    abstract = [k for k, e in reg.items() if "file" not in e]
    used = {e.get("file") for e in reg.values()}
    other = [f"- `{f.rsplit('/', 1)[1]}`: {r['url']}" for f, r in m.items() if f.startswith("data/raw/papers/") and f.rsplit("/", 1)[1] not in used]
    late = m[f"data/raw/licences/{abstract[0]}.html"]["retrieved_utc"].replace("T", " ").rstrip("Z") + " UTC"
    unread = "\n".join(f"- **{a}:** {t}. " + (f"[doi:{d}](https://doi.org/{d.replace('(', '%28').replace(')', '%29')})" if d else "") for a, t, d in UNREAD).replace(". \n", ".\n")
    dead = "\n".join(f"- **{k}**, https://doi.org/{bib[k]['doi']}: {why}." for k, why in DEAD.items())
    dead += "\n\nThe DOI links of caldara2022, diebold1991, mahrous2026 and stockwatson2002 refuse scripts with 403 and open in a browser."
    return (HEAD.format(n=len(bib), read=len(bib) - len(abstract), abstract=" and ".join(abstract)) + "\n".join(rows) + "\n"
            + TAIL.format(abstract=" and ".join(abstract), late=late, kept="\n".join(kept), dead=dead, unread=unread, other=OTHER + "\n".join(other)))


if __name__ == "__main__":
    (ROOT / "report/SOURCES.md").write_text(text())
