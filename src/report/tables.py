"""LaTeX tables and macros in report/generated. The estimates in the paper come from here and are not typed by hand."""
from __future__ import annotations

import json

import pandas as pd
import yaml

from src.fetch.cache import ROOT
from src.fetch.daily_panel import PANEL
from src.report.figures import LABEL, all_figures
from src.report.numbers import LOAD, ci, f, numbers, p, pct, two

OUT = ROOT / "report/generated"
MODEL = {"Ridge": "Ridge", "ElasticNet": "Elastic net", "RandomForest": "Random forest", "HistGradientBoosting": "Boosting"}
TARGET = {"r1": "1-day return", "r5": "5-day return", "abs1": "Next-day absolute return"}


def tex(s: str) -> str:
    for a, b in (("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#"), ("^", r"\^{}")):
        s = s.replace(a, b)
    return s.replace("\u2212", "$-$")


def write(name, spec, head, rows, long=False, caption="", label="", size=r"\small"):
    body = "\n".join(r if isinstance(r, str) else " & ".join(tex(str(x)) for x in r) + r" \\" for r in rows)
    if long:
        n = spec.count("l") + spec.count("r") + spec.count("p{")
        t = (f"{{{size}\n\\begin{{longtable}}{{{spec}}}\n\\caption{{{caption}}}\\label{{{label}}}\\\\\n\\toprule\n{head} \\\\\n\\midrule\n\\endfirsthead\n"
             f"\\toprule\n{head} \\\\\n\\midrule\n\\endhead\n\\midrule\\multicolumn{{{n}}}{{r}}{{continued on the next page}}\\\\\n\\endfoot\n\\bottomrule\n\\endlastfoot\n{body}\n\\end{{longtable}}}}\n")
    else:
        t = f"\\begin{{tabular}}{{{spec}}}\n\\toprule\n{head} \\\\\n\\midrule\n{body}\n\\bottomrule\n\\end{{tabular}}\n"
    (OUT / f"{name}.tex").write_text(t)


def mid(text, n):
    return rf"\addlinespace\multicolumn{{{n}}}{{l}}{{\textit{{{text}}}}} \\"


def results():
    m, r = LOAD("main"), LOAD("robustness")
    M, X, Y, A = m["main"], m["matched"], m["yardstick"], m["arms"]
    rows = [mid("Yardstick", 6), ["Political group alone", f(Y["est"]), ci(Y["lo"], Y["hi"]), p(Y["p"]), "", f"{Y['steps']}"], mid("Main test", 6)]
    for lab, e in (("", M),) :
        rows += [["H1: average gap", f(e["theta1"]), ci(e["theta1_lo"], e["theta1_hi"]), p(e["p1"]), p(e["p1_holm"]), f"{e['steps']}"],
                 ["H2: change in the gap", f(e["b2"]), ci(e["b2_lo"], e["b2_hi"]), p(e["p2_calibrated"]), p(e["p2_holm"]), f"{e['steps']}"]]
    rows += [mid("Matched version", 6), ["H1: average gap", f(X["theta1"]), ci(X["theta1_lo"], X["theta1_hi"]), p(X["p1"]), p(X["p1_holm"]), f"{X['steps']}"],
             ["H2: change in the gap", f(X["b2"]), ci(X["b2_lo"], X["b2_hi"]), p(X["p2_calibrated"]), p(two(X)), f"{X['steps']}"]]
    write("tab_main", "lrrrrr", "Test & Estimate & 95\\% interval & $p$ & Holm $p$ & Steps", rows)
    rows = []
    for a, n in (("political", "Political"), ("portwatch", "PortWatch")):
        e, l = A[a]["early"], A[a]["late"]
        rows.append([n, f(e["est"]), ci(e["lo"], e["hi"]), f(l["est"]), ci(l["lo"], l["hi"])])
    write("tab_arms", "lrrrr", "Contracts & Before 1 August & 95\\% interval & From 1 August & 95\\% interval", rows)
    row = lambda n, e: [n, f(e["theta1"]), ci(e["theta1_lo"], e["theta1_hi"]), p(e["p1"]), f(e["b2"]), ci(e["b2_lo"], e["b2_hi"]), p(e["p2_calibrated"]), p(two(e)), f"{e['steps']}"]
    write("tab_robust", "lrrrrrrrr", "Version & H1 & 95\\% interval & $p$ & H2 & 95\\% interval & $p$ & Holm $p$ & Steps",
          [row("Main test", M), row("Matched version", X)] + [row(LABEL[x["name"]], x) for x in r["variants"]])
    q = {c["id"]: c["question"] for c in yaml.safe_load((ROOT / "config/contracts.yaml").read_text())}
    loo = sorted(r["leave_one_out"], key=lambda x: (x["arm"] != "portwatch", q[x["id"]]))
    write("tab_loo", "p{9.2cm}rrrrr", "Contract left out & H1 & $p$ & H2 & $p$ & Holm $p$",
          [[q[x["id"]], f(x["theta1"]), p(x["p1"]), f(x["b2"]), p(x["p2_calibrated"]), p(two(x))] for x in loo], True,
          "The main test with one contract left out at a time. $p$ for H2 is calibrated, and Holm $p$ is the same value after the correction for two tests.", "tab:loo", r"\footnotesize")


def checks():
    a, b = json.loads((ROOT / "results/after_timing.json").read_text())["main"], json.loads((ROOT / "results/after_replication.json").read_text())
    V = (("Registered test", a["registered"]), ("Without steps that use late odds prices", a["late_prices_dropped"]),
         ("Without the four missed changes of delivery month", a["missed_changes_dropped"]), ("Without either", a["both"]),
         ("Without prices stamped before the contract's listed start", b["after_listed_start"]), ("Odds changes not winsorised", b["not_winsorised"]))
    c = json.loads((ROOT / "results/after_second_audit.json").read_text())
    V += (("Not winsorised, without 12 June 12:00 to 15 June 00:00 UTC", c["uncapped_without_step"]),)
    row = lambda n, e: [n, f(e["theta1"]), ci(e["theta1_lo"], e["theta1_hi"]), p(e["p1"]), f(e["b2"]), ci(e["b2_lo"], e["b2_hi"]), p(e["p2_calibrated"]), p(two(e)), e["steps"]]
    head = "Version & H1 & 95\\% interval & $p$ & H2 & 95\\% interval & $p$ & Holm $p$ & Steps"
    write("tab_checks", r">{\raggedright\arraybackslash}p{4.4cm}rrrrrrrr", head, [row(n, e) for n, e in V])
    F = (("hormuz_agreement", "agreement on the strait"), ("blockade_end", "end of the blockade"), ("peace_deal", "peace deal"),
         ("nuclear_deal", "nuclear agreement"), ("final_nuclear_deal", "final nuclear deal"))
    assert {k for k, _ in F} == set(c["without_family"])
    write("tab_family", r">{\raggedright\arraybackslash}p{4.4cm}rrrrrrrr", head, [row("Registered test", a["registered"])]
          + [row(f"Without {n} ({c['without_family'][k]['contracts']} contracts)", c["without_family"][k]) for k, n in F] + [row("Without the controls", c["without_controls"])])


def contracts():
    c = yaml.safe_load((ROOT / "config/contracts.yaml").read_text())
    rows = []
    for arm, n in (("portwatch", "PortWatch group"), ("political", "Political group")):
        rows.append(mid(n, 4))
        for x in sorted((x for x in c if x["arm"] == arm and x["eligible"]), key=lambda x: (x["family"], x["deadline_utc"])):
            rows.append([x["question"], x["id"], f"{pd.Timestamp(x['deadline_utc']).tz_convert('America/New_York'):%-d %b %Y}", f"{x['volume_usd'] / 1e6:.1f}"])
    write("tab_contracts", "p{9.2cm}rrr", "Contract & Polymarket id & Deadline & Volume", rows, True,
          "The 83 contracts in the main sample. Deadlines are at 23:59:59 New York time. Volume is lifetime volume in millions of US dollars on 26 December 2026.",
          "tab:contracts", r"\footnotesize")
    write("tab_panel", r"l>{\raggedright\arraybackslash}p{11cm}", "Group & Series", [[g.capitalize(), ", ".join(s for s, (h, _) in PANEL.items() if h == g)] for g in dict.fromkeys(h for h, _ in PANEL.values())])


def gate():
    g = LOAD("gate/power")["scenarios"]
    lab = {"gap 0.4 vs 0.2": "Political 0.4, PortWatch 0.2", "PortWatch 0.4 to 0.1": "PortWatch falls from 0.4 to 0.1", "both 0.4": "Both 0.4", "no effect": "Both 0"}
    write("tab_power", "lrrrrr", "Injected correlation & Mean H1 & Mean H2 & H1 rejects, \\% & H2 rejects, \\% & H2 calibrated, \\%",
          [[n, f(g[k]["h1_mean"]), f(g[k]["h2_mean"]), pct(g[k]["h1_reject"]), pct(g[k]["h2_reject"]), pct(g[k]["h2_reject_calibrated"])] for k, n in lab.items()])
    v = pd.read_csv(ROOT / "results/gate/visibility.csv", parse_dates=["start", "end"]).sort_values(["start", "end"])
    write("tab_visibility", "llrrrr", "Window & Publisher & Share of pre-war, \\% & Tankers, estimated & Tankers, visible & Ratio",
          [[f"{r.start:%-d %b} to {r.end:%-d %b}", r.publisher, pct(r.share, 0), f(r.estimated, 1), f(r.visible, 1), f(r.ratio)] for r in v.itertuples()])


def favar():
    v = LOAD("favar")
    lab = {"political first": "Factors, political, PortWatch", "portwatch first": "Factors, PortWatch, political",
           "odds before factors, political first": "Political, PortWatch, factors", "odds before factors, portwatch first": "PortWatch, political, factors"}
    c = lambda q, a, i=9: [pct(q[f"fevd_{a}"]["median"][i]), f"{pct(q[f'fevd_{a}']['lo90'][i])} to {pct(q[f'fevd_{a}']['hi90'][i])}"]
    row = lambda n, q: [n] + c(q, "pol") + c(q, "pw") + ["$<$0.01" if q["prob_h3"] < 0.005 else f(q["prob_h3"], 2)]
    rows = [mid("Three factors, whole sample", 6)] + [row(lab[k], q) for k, q in v["main"].items()]
    for t, d in (("Two factors", "2 factors, "), ("Five factors", "5 factors, ")):
        rows += [mid(t, 6)] + [row(lab[o], v["factors"][d + o]) for o in ("political first", "portwatch first")]
    rows += [mid("Sample from 22 April", 6)] + [row(lab[o], v["from_22_april"][o]) for o in ("political first", "portwatch first")]
    write("tab_favar", "lrrrrr", "Ordering & Political & 90\\% band & PortWatch & 90\\% band & $P$", rows)


def forecasts():
    F = LOAD("forecast")
    for name, t in (("tab_forecast", F["table"]), ("tab_forecast_every", F["every_contract"])):
        rows = []
        for tg, n in TARGET.items():
            T = [x for x in t if x["target"] == tg]
            rows.append(mid(f"{n}, {T[0]['test_days']} test days", 9))
            rows.append(["Zero return" if tg != "abs1" else "Average so far", "0.0", "0.0", "0.0", "", "", "", "", ""])
            for x in T:
                b, c = x["B_vs_A"], x["C_vs_B"]
                rows.append([MODEL[x["model"]], pct(x["r2_A"]), pct(x["r2_B"]), pct(x["r2_C"]), p(b["cw_p"]), p(b["cw_p_holm"]), p(c["cw_p"]), p(c["cw_p_holm"]),
                             ", ".join("none" if e["cw_p"] == 0.5 else pct(e["detectable"]) for e in (b, c))])
        write(name, "lrrrrrrrr", "& \\multicolumn{3}{c}{Out-of-sample $R^2$, \\%} & \\multicolumn{2}{c}{B against A} & \\multicolumn{2}{c}{C against B} & Detectable \\\\\n"
              "Model & A & B & C & $p$ & Holm & $p$ & Holm & gain, pp", rows)
    rows = []
    q = lambda x: "$<$0.001" if x < 0.001 else p(x)      # these come from a normal distribution, so the floor of the bootstrap does not apply
    for tg, n in TARGET.items():
        for x in (x for x in F["table"] if x["target"] == tg):
            rows.append([n, MODEL[x["model"]], p(x["B_vs_A"]["dm_p"]), p(x["C_vs_B"]["dm_p"]), q(x["cw_bench_A"]), q(x["cw_bench_B"]), q(x["cw_bench_C"])])
    write("tab_dm", "llrrrrr", "Target & Model & B against A & C against B & A & B & C", rows)
    I = pd.DataFrame(F["importance"])
    rows = []
    for tg, n in TARGET.items():
        rows.append(mid(n, 5))
        T = I[I.target == tg]
        for g in dict.fromkeys(T.group):
            cell = lambda m: (lambda r: f"{pct(r.increase)} [{pct(r.lo)}, {pct(r.hi)}]")(T[(T.group == g) & (T.model == m)].iloc[0])
            rows.append([g[0].upper() + g[1:]] + [cell(m) for m in MODEL])
    write("tab_importance", "lrrrr", "Group & " + " & ".join(MODEL.values()), rows)


def macros():
    lines = [f"\\newcommand{{\\{k}}}{{{tex(v)}}}" for k, v in numbers().items()]
    m = LOAD("main")["meta"]
    lines += [f"\\newcommand{{\\PreregHash}}{{\\texttt{{{m['preregistration_commit'][:10]}}}}}", f"\\newcommand{{\\CodeHash}}{{\\texttt{{{m['code_commit'][:10]}}}}}",
              f"\\newcommand{{\\RunTime}}{{{m['run_utc'][11:16]}}}"]
    (OUT / "numbers.tex").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    macros()
    results()
    checks()
    contracts()
    gate()
    favar()
    forecasts()
    all_figures()
    (ROOT / "results/numbers.json").write_text(json.dumps(numbers(), indent=1, ensure_ascii=False) + "\n")
