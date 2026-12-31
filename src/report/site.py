"""Writes the dashboard's JSON files and fills the numbers into the page, the README and the portfolio card."""
from __future__ import annotations

import json
import re
import shutil

import numpy as np
import pandas as pd
import yaml

from src.analysis.common import sample
from src.fetch.brent_spot import spot
from src.fetch.cache import ROOT
from src.fetch.portwatch import daily as portwatch_daily
from src.gate.coverage import panel
from src.report.figures import LABEL, index_series
from src.report.numbers import LOAD, numbers, two

SITE, DERIVED = ROOT / "site", ROOT / "data/derived"
RULES = {
    "traffic_normal": ("IMF PortWatch ship count", "Pays out if PortWatch's 7-day average for the strait is at least 60 transit calls a day for any date up to the deadline. The figure may be published up to 14 days later. Ships that PortWatch does not report do not count, whatever other sources say."),
    "blockade_end": ("Announcement by the US government", "Pays out if the United States publicly and officially announces that its naval blockade of Iranian ships has ended or is suspended."),
    "final_nuclear_deal": ("Signature or formal adoption by both countries", "Pays out if the United States and Iran sign or formally adopt a final written agreement that follows the one announced on 14 June 2026."),
    "hormuz_agreement": ("Announcement by both countries", "Pays out if both countries announce that they accept the same agreement in which Iran commits to letting ships through the strait."),
    "nuclear_deal": ("Official announcement or credible reporting", "Pays out if the United States and Iran announce an agreement on Iran's nuclear programme."),
    "nuclear_deal_signed": ("Signature or formal adoption by both countries", "Pays out if the United States and Iran sign or formally adopt a written agreement that puts at least one measurable limit on Iran's nuclear programme."),
    "peace_deal": ("Official information or credible reporting", "Pays out if the United States and Iran sign, or both clearly confirm, an agreement that ends hostilities for good. Temporary ceasefires do not count."),
}
SIGNED = {"7523883", "7523884", "7523885", "7523886"}       # same family in the study, but the rules of these four ask for a signed text
EVENTS = [("2026-04-07", "Two-week ceasefire"), ("2026-06-14", "US and Iran announce an agreement"), ("2026-07-13", "US announces return of blockade"), ("2026-08-01", "Almost no tankers visible from here")]


def r(x, d=7):
    """Seven decimals, so that the page rounds once, when it shows a number."""
    return None if x is None or not np.isfinite(x) else round(float(x), d)


def dump(name, obj):
    (SITE / "data").mkdir(parents=True, exist_ok=True)
    (SITE / f"data/{name}.json").write_text(json.dumps(obj, separators=(",", ":"), ensure_ascii=False) + "\n")


def export():
    q, b = index_series(), spot()["2026-03-10":"2026-11-25"]
    dump("index", dict(dates=[f"{t:%Y-%m-%d}" for t in q.index], political=[r(x, 4) for x in q.pol], portwatch=[r(x, 4) for x in q.pw],
                       brent=dict(dates=[f"{t:%Y-%m-%d}" for t in b.index], usd=[r(x, 2) for x in b]), events=EVENTS))
    w = portwatch_daily().set_index("date")
    s = w.n_tanker.rolling(7).mean()["2026-02-01":"2026-11-30"]
    v = pd.read_csv(ROOT / "results/gate/visibility.csv").sort_values(["start", "end"])
    dump("visibility", dict(dates=[f"{t:%Y-%m-%d}" for t in s.index], visible=[r(x, 4) for x in s],
                            estimates=[dict(publisher=e.publisher, start=e.start, end=e.end, tankers=r(e.estimated, 4), visible=r(e.visible, 4), share=r(e.share, 6), ratio=r(e.ratio, 6),
                                            source=e.source) for e in v.itertuples()]))
    m, rb, f, fc = LOAD("main"), LOAD("robustness"), LOAD("favar"), LOAD("forecast")
    est = lambda e: dict(h1=[r(e[k]) for k in ("theta1", "theta1_lo", "theta1_hi")], h1_p=r(e["p1"]), h2=[r(e[k]) for k in ("b2", "b2_lo", "b2_hi")], h2_p=r(e["p2_calibrated"]), h2_two=r(two(e)), steps=e["steps"])
    dump("results", dict(
        arms={a: {k: [r(m["arms"][a][k][z]) for z in ("est", "lo", "hi")] for k in ("early", "late")} for a in ("political", "portwatch")},
        tests=[dict(name="Main test", **est(m["main"])), dict(name="Matched version", **est(m["matched"]))] + [dict(name=LABEL[x["name"]], **est(x)) for x in rb["variants"]],
        placebo=dict(dates=[d[:10] for d in rb["placebo"]["dates"]], b2=[r(x) for x in rb["placebo"]["b2"]], estimate=r(rb["placebo"]["estimate"])),
        favar=[dict(name=n, prob=r(f["main"][k]["prob_h3"]), **{a: [r(100 * f["main"][k][f"fevd_{z}"][c][9]) for c in ("median", "lo90", "hi90")] for a, z in (("political", "pol"), ("portwatch", "pw"))})
               for k, n in (("political first", "Factors, political, PortWatch"), ("portwatch first", "Factors, PortWatch, political"),
                            ("odds before factors, political first", "Political, PortWatch, factors"), ("odds before factors, portwatch first", "PortWatch, political, factors"))],
        forecast=[dict(target=x["target"], model=x["model"], days=x["test_days"], r2=[r(100 * x[f"r2_{s_}"]) for s_ in "ABC"],
                       p=[r(x["B_vs_A"]["cw_p_holm"]), r(x["C_vs_B"]["cw_p_holm"])]) for x in fc["table"]]))
    p, used = panel(eligible_only=False), set(sample().id)
    c = [x for x in yaml.safe_load((ROOT / "config/contracts.yaml").read_text())]
    out = []
    for x in sorted(c, key=lambda x: (x["arm"] != "portwatch", x["family"], x["deadline_utc"])):
        h = p[p.id == x["id"]].sort_values("t")
        if not len(h):
            continue
        out.append(dict(id=x["id"], question=x["question"], arm=x["arm"], family="nuclear_deal_signed" if x["id"] in SIGNED else x["family"], deadline=f"{pd.Timestamp(x['deadline_utc']).tz_convert('America/New_York'):%Y-%m-%d}",
                        volume=round(x["volume_usd"]), main=bool(x["eligible"]), used=x["id"] in used, outcome={'["1", "0"]': "Yes", '["0", "1"]': "No"}.get(x["outcome_prices"], "Open") if x["closed"] else "Open",
                        slug=x["slug"], start=f"{h.t.iloc[0]:%Y-%m-%dT%H}", hours=[int((t - h.t.iloc[0]).total_seconds() // 3600) for t in h.t], price=[r(y, 4) for y in h.price]))
    dump("contracts", dict(rules={k: dict(settles=a, rule=t) for k, (a, t) in RULES.items()}, contracts=out))
    DERIVED.mkdir(parents=True, exist_ok=True)
    p["days"] = p.days.round(4)
    p.sort_values(["id", "t"])[["id", "arm", "family", "t", "price", "days", "usable"]].to_csv(DERIVED / "odds_12h.csv", index=False)
    q.round(3).rename(columns=dict(pol="political_60d_pct", pw="portwatch_60d_pct")).to_csv(DERIVED / "odds_index.csv", index_label="date")
    w["2025-01-01":][["n_tanker", "n_total"]].to_csv(DERIVED / "portwatch_hormuz.csv")


def fill(text, N):
    miss = sorted(set(re.findall(r"\{\{(\w+)\}\}", text)) - set(N))
    assert not miss, miss
    return re.sub(r"\{\{(\w+)\}\}", lambda k: N[k[1]], text)


def rows(N):
    """HTML of the forecast table, so the page can be read without scripts."""
    T = LOAD("forecast")["table"]
    names = {"r1": "Brent return over the next day", "r5": "Brent return over the next 5 days", "abs1": "Size of the next day's move"}
    models = {"Ridge": "Ridge regression", "ElasticNet": "Elastic net", "RandomForest": "Random forest", "HistGradientBoosting": "Gradient boosting"}
    from src.report.numbers import p as pv, pct
    h = []
    for t, n in names.items():
        X = [x for x in T if x["target"] == t]
        h.append(f'<tbody><tr class="group"><th colspan="6" scope="colgroup">{n}, {X[0]["test_days"]} test days</th></tr>')
        h.append(f'<tr class="bench"><th scope="row">Benchmark: {"no change" if t != "abs1" else "average move so far"}</th><td>0.0</td><td>0.0</td><td>0.0</td><td></td><td></td></tr>')
        for x in X:
            h.append(f'<tr><th scope="row">{models[x["model"]]}</th>' + "".join(f"<td>{pct(x[f'r2_{s}'])}</td>" for s in "ABC") +
                     f'<td>{pv(x["B_vs_A"]["cw_p_holm"])}</td><td>{pv(x["C_vs_B"]["cw_p_holm"])}</td></tr>')
        h.append("</tbody>")
    return "\n".join(h)


def pages():
    N = numbers()
    T = ROOT / "src/report/templates"
    N_html = N | {"ForecastRows": rows(N)}
    (SITE / "index.html").write_text(fill((T / "index.html").read_text(), N_html))
    (ROOT / "README.md").write_text(fill((T / "README.md").read_text(), N))
    (ROOT / "docs/portfolio_card.html").write_text(fill((T / "card.html").read_text(), N))
    pdf = ROOT / "report/report.pdf"
    if pdf.exists():
        shutil.copy(pdf, SITE / "report.pdf")


if __name__ == "__main__":
    export()          # first, because the numbers read the derived PortWatch series
    pages()
