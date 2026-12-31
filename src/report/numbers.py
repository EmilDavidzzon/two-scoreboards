"""Every number used in the paper, the site, the README and the portfolio card, formatted once."""
from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal

import numpy as np
import pandas as pd

from src.fetch.cache import ROOT
from src.model.estimator import holm

LOAD = lambda n: json.loads((ROOT / f"results/{n}.json").read_text())


def f(x, d=3):
    q = Decimal(str(round(float(x), 10))).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP)
    return f"{q:.{d}f}".replace("-", "\u2212") if q != 0 else f"{0:.{d}f}"


def p(x):
    return "0.0005" if x <= 0.0005 else f(x, 3) if x < 0.1 else f(x, 2)


def pct(x, d=1):
    return f(100 * x, d)


def ci(lo, hi, d=3):
    return f"{f(lo, d)} to {f(hi, d)}"


def two(e) -> float:
    """Calibrated p-value of the change after the break, after Holm's correction for the two tests."""
    return float(holm([e["p1"], e["p2_calibrated"]])[1])


def numbers() -> dict[str, str]:
    m, r, v, c = LOAD("main"), LOAD("robustness"), LOAD("favar"), LOAD("forecast")
    g, gs = LOAD("gate/power"), LOAD("gate/power_start_only")
    vis = pd.read_csv(ROOT / "results/gate/visibility.csv")
    N = {}
    M, Y, A, X = m["main"], m["yardstick"], m["arms"], m["matched"]
    for k, e in (("Main", M), ("Match", X)):
        N |= {f"{k}HoneEst": f(e["theta1"]), f"{k}HoneCI": ci(e["theta1_lo"], e["theta1_hi"]), f"{k}HoneP": p(e["p1"]),
              f"{k}HoneHolm": p(e["p1_holm"]), f"{k}HtwoEst": f(e["b2"]), f"{k}HtwoCI": ci(e["b2_lo"], e["b2_hi"]), f"{k}HtwoP": p(e["p2"]),
              f"{k}HtwoCal": p(e["p2_calibrated"]), f"{k}HtwoHolm": p(two(e)), f"{k}Steps": f"{e['steps']}",
              f"{k}Early": f"{e['steps_early']}", f"{k}Late": f"{e['steps_late']}", f"{k}Rows": f"{e['rows']:,}",
              f"{k}Pw": f"{e['contracts_pw']}", f"{k}Pol": f"{e['contracts_pol']}", f"{k}Contracts": f"{e['contracts_pw'] + e['contracts_pol']}"}
    N |= {"MainHoneHigh": f(M["theta1_hi"]), "MainHoneLow": f(M["theta1_lo"]), "MainHtwoHigh": f(M["b2_hi"])}
    N |= {"YardEst": f(Y["est"]), "YardCI": ci(Y["lo"], Y["hi"]), "YardP": p(Y["p"]), "YardSteps": f"{Y['steps']}", "YardRows": f"{Y['rows']:,}",
          "PwAloneEst": f(m["portwatch_alone"]["est"]), "PwAloneCI": ci(m["portwatch_alone"]["lo"], m["portwatch_alone"]["hi"]),
          "PwAloneP": p(m["portwatch_alone"]["p"]), "PwAloneRows": f"{m['portwatch_alone']['rows']:,}"}
    N["GapShareOfYard"] = f"{100 * M['theta1_hi'] / -Y['est']:.0f}"
    N["YardOddsPct"] = f"{100 * (1 - np.exp(Y['est'])):.0f}"
    for a, k in (("political", "Pol"), ("portwatch", "Pw")):
        for q, s in (("early", "Early"), ("late", "Late")):
            e = A[a][q]
            N |= {f"Arm{k}{s}": f(e["est"]), f"Arm{k}{s}CI": ci(e["lo"], e["hi"]), f"Arm{k}{s}P": p(e["p"])}
    N["HtwoShare"] = f"{100 * M['b2_hi'] / -A['portwatch']['early']['est']:.0f}"
    s = X["match_share"]
    N |= {"MatchShareLate": f"{100 * s['late']:.0f}", "MatchShareEarly": f"{100 * s['early']:.0f}", "MatchN": f"{s['pw_matched']}", "MatchOf": f"{s['pw_rows']}"}
    R = {x["name"]: x for x in r["variants"]}
    for n, k in (("wti", "Wti"), ("daily", "Daily"), ("limits", "Limits"), ("break_july", "July"), ("jumps_adjusted", "Adj"), ("jumps_kept", "Kept"),
                 ("start_only", "Start"), ("darkness", "Dark"), ("extra", "Extra"), ("break_september", "Sept"), ("lead_lag", "LeadLag")):
        e = R[n]
        N |= {f"Rob{k}Hone": f(e["theta1"]), f"Rob{k}HoneCI": ci(e["theta1_lo"], e["theta1_hi"]), f"Rob{k}HoneP": p(e["p1"]), f"Rob{k}Htwo": f(e["b2"]),
              f"Rob{k}HtwoCI": ci(e["b2_lo"], e["b2_hi"]), f"Rob{k}HtwoCal": p(e["p2_calibrated"]), f"Rob{k}HtwoHolm": p(two(e)), f"Rob{k}Steps": f"{e['steps']}"}
    N |= {"RobLagCoef": f(R["lead_lag"]["pw_r_lag"]), "RobLeadCoef": f(R["lead_lag"]["pw_r_lead"])}
    t1, b2 = [x["theta1"] for x in r["variants"]], [x["b2"] for x in r["variants"]]
    N |= {"RobN": f"{len(t1)}", "RobHoneMin": f(min(t1)), "RobHoneMax": f(max(t1)), "RobHtwoMin": f(min(b2)), "RobHtwoMax": f(max(b2)),
          "RobHonePass": f"{sum(x['p1'] < .05 for x in r['variants'])}", "RobHtwoPass": f"{sum(x['p2_calibrated'] < .05 for x in r['variants'])}"}
    L = r["leave_one_out"]
    N |= {"LooN": f"{len(L)}", "LooHoneMin": f(min(x["theta1"] for x in L)), "LooHoneMax": f(max(x["theta1"] for x in L)), "LooHonePmin": p(min(x["p1"] for x in L)),
          "LooHtwoMin": f(min(x["b2"] for x in L)), "LooHtwoMax": f(max(x["b2"] for x in L)), "LooHtwoCalMin": p(min(x["p2_calibrated"] for x in L))}
    N |= {"PlaceboN": f"{r['placebo']['n']}", "PlaceboShare": pct(r["placebo"]["share_at_least"], 1)}
    # gate
    S = g["scenarios"]
    N |= {"PowerHone": pct(S["gap 0.4 vs 0.2"]["h1_reject"]), "FalseHone": pct(S["no gap"]["h1_reject"]), "PowerHtwo": pct(S["PortWatch 0.4 to 0.1"]["h2_reject_calibrated"]),
          "FalseHtwo": pct(S["no gap"]["h2_reject_calibrated"]), "FalseHtwoRaw": pct(S["no gap"]["h2_reject"]), "CutHtwo": f"{g['h2_cutoff']['0.05']:.3f}",
          "PowerSims": f"{g['sims']:,}", "GapSix": f(S["gap 0.4 vs 0.2"]["h1_mean"]), "DropSix": f(S["PortWatch 0.4 to 0.1"]["h2_mean"]),
          "PowerTimes": f"{round(10 * S['gap 0.4 vs 0.2']['h1_reject'])}", "PowerHoneHalf": pct(S["PortWatch 0.4 to 0.1"]["h1_reject"]),
          "PowerHoneStart": pct(gs["scenarios"]["gap 0.4 vs 0.2"]["h1_reject"]), "PowerHtwoStart": pct(gs["scenarios"]["PortWatch 0.4 to 0.1"]["h2_reject_calibrated"]),
          "SdPol": f(g["info"]["sd_pol"]), "SdPw": f(g["info"]["sd_pw"]), "ArmCorr": f(g["info"]["corr_arms"], 2),
          "SdPwEarly": f(g["info"]["sd_pw_early"]), "SdPwLate": f(g["info"]["sd_pw_late"])}
    # not registered: answers to the referee report
    q = LOAD("after_audit")
    fam = q["families"]
    e, l = sum(fam["early"].values()), sum(fam["late"].values())
    new = [k for k in fam["late"] if k in ("blockade_end", "hormuz_agreement")]
    N |= {"PowerLoss": pct(q["full_loss"]["h2_power"], 0), "PowerHoneHolm": pct(q["h1_power_at_gate_gap_holm"]), "GapEighty": f(q["h1_gap_80"]), "DropEighty": f(q["h2_drop_80"]),
          "GapDiscount": f(q["discount"]["gap"]), "PowerDiscount": pct(q["discount"]["h1_power"], 0),
          "GapLate": f(q["late_gap"]["est"]), "GapLateCI": ci(q["late_gap"]["lo"], q["late_gap"]["hi"]), "GapSixShare": f"{100 * S['gap 0.4 vs 0.2']['h1_mean'] / -Y['est']:.0f}",
          "GapSixShareTen": f"{round(10 * S['gap 0.4 vs 0.2']['h1_mean'] / -Y['est']) * 10}",
          "ShareFamGone": pct(sum(n for k, n in fam["early"].items() if k not in fam["late"]) / e, 0),
          "ShareFamLate": pct(sum(fam["late"][k] for k in new) / l, 0), "ShareFamLateBefore": pct(sum(fam["early"].get(k, 0) for k in new) / e, 0)}
    q, w, j = LOAD("after_replication"), LOAD("after_timing"), LOAD("gate/jumps_as_missing")
    N |= {"GthreeSteps": f"{j['steps']}", "GthreeStrictN": f"{j['without_jumps']}", "GthreeStrict": pct(j["without_jumps_share"]),
          "GthreeAllN": f"{j['without_all']}", "GthreeAll": pct(j["without_all_share"])}
    for e, k in ((q["not_winsorised"], "Raw"), (q["after_listed_start"], "Listed"), (w["main"]["both"], "Fix"), (w["main"]["late_prices_dropped"], "Ontime"),
                 (w["main"]["missed_changes_dropped"], "Missed")):
        N |= {f"Rob{k}Hone": f(e["theta1"]), f"Rob{k}HoneCI": ci(e["theta1_lo"], e["theta1_hi"]), f"Rob{k}HoneP": p(e["p1"]), f"Rob{k}Htwo": f(e["b2"]),
              f"Rob{k}HtwoCI": ci(e["b2_lo"], e["b2_hi"]), f"Rob{k}HtwoCal": p(e["p2_calibrated"]), f"Rob{k}HtwoHolm": p(two(e)), f"Rob{k}HtwoP": p(e["p2"]), f"Rob{k}Steps": f"{e['steps']}"}
    N |= {"RobRawHoneHigh": f(q["not_winsorised"]["theta1_hi"]), "RobRawRows": f"{q['winsorised_rows']}", "RobListedRows": f"{q['prices_before_start']['rows']}",
          "RobStalePolEarly": pct(q["share_unchanged"]["political_early"], 0), "RobStalePolLate": pct(q["share_unchanged"]["political_late"], 0),
          "RobStaleEarly": pct(q["share_unchanged"]["portwatch_early"], 0), "RobStaleLate": pct(q["share_unchanged"]["portwatch_late"], 0),
          "TimeLate": f"{w['late_prices']['late']}", "TimePoints": f"{w['late_prices']['points']:,}", "TimeWorst": f"{sum(w['late_prices']['worst'].values())}"}
    v1 = {k.split("|")[0]: x for k, x in w["index_versions"].items() if k.endswith("political first")}
    v2 = {k.split("|")[0]: x for k, x in w["index_versions"].items() if k.endswith("portwatch first")}
    alt = [x["prob"] for k, x in v1.items() if k != "published"]
    N |= {"VarIndexMax": f(w["political_index"]["max"], 1), "VarIndexShare": pct(w["political_index"]["share_top5"], 0), "VarAltMin": f(min(alt), 2), "VarAltMax": f(max(alt), 2),
          "VarAltTwoMax": f(max(x["prob"] for k, x in v2.items() if k != "published"), 2),
          "VarFixOne": f(w["favar_corrected"]["political first"]["prob"], 2), "VarFixTwo": f(w["favar_corrected"]["portwatch first"]["prob"], 2)}
    t = w["forecast_corrected"]["table"]
    ps = [(r[q]["cw_p"], r[q]["cw_p_holm"]) for r in t for q in ("B_vs_A", "C_vs_B")]
    N |= {"FcFixMinP": p(min(a for a, _ in ps)), "FcFixMinHolm": p(min(b for _, b in ps)),
          "FcFixBestFive": pct(max(r[f"r2_{s}"] for r in t if r["target"] == "r5" for s in "ABC"))}
    # not registered: added after the critique
    N["PowerLossHolm"] = pct(LOAD("after_critique_power")["h2_power_holm"], 0)
    q = LOAD("after_critique")
    for name, e in (("GapEarly", q["brent"]["before"]), ("GapWtiEarly", q["wti"]["before"]), ("GapWtiLate", q["wti"]["after"])):
        N |= {name: f(e["est"]), name + "CI": ci(e["lo"], e["hi"])}
    e = q["without_one_control"]["distance_from_even"]
    N |= {"RobNoDistHtwo": f(e["b2"]), "RobNoDistHtwoCal": p(e["p2_calibrated"]), "RobNoDistHtwoHolm": p(two(e))}
    for k, e in (("NoPause", q["without_war_phase"]["pause_1_to_30_august"]), ("NoStrikes", q["without_war_phase"]["strikes_8_july_to_1_august"])):
        N |= {f"Rob{k}Htwo": f(e["b2"]), f"Rob{k}HtwoCal": p(e["p2_calibrated"]), f"Rob{k}HtwoHolm": p(two(e))}
    e, u = q["expiry_steps_kept"], q["one_unit_of_return_per_cent"]
    N |= {"ExpSteps": f"{e['steps']}", "ExpHone": f(e["theta1"]), "ExpHoneCI": ci(e["theta1_lo"], e["theta1_hi"]), "ExpHtwo": f(e["b2"]), "ExpHtwoCI": ci(e["b2_lo"], e["b2_hi"]),
          "VolAll": f(u["all"], 1), "VolEarly": f(u["before"], 1), "VolLate": f(u["after"], 1), "RobRawYard": f(LOAD("after_replication")["not_winsorised"]["yardstick"])}
    # not registered: answers to the second audit
    q = LOAD("after_second_audit")
    F = q["without_family"]
    for e, k in ((q["uncapped_without_step"], "Step"), (F["final_nuclear_deal"], "NoFinal"), (F["blockade_end"], "NoBlockade"), (q["without_controls"], "NoControls")):
        N |= {f"Rob{k}Hone": f(e["theta1"]), f"Rob{k}HoneCI": ci(e["theta1_lo"], e["theta1_hi"]), f"Rob{k}Htwo": f(e["b2"]), f"Rob{k}HtwoCI": ci(e["b2_lo"], e["b2_hi"])}
    e, z = q["political_late_without_blockade"], q["visibility"]
    k, t = z["kpler"], {x["start"][5:7]: x for x in z["table_b6"]}
    N |= {"ArmPolLateRest": f(e["est"]), "ArmPolLateRestCI": ci(e["lo"], e["hi"]), "VisVolLate": pct(z["with_volumes_late"], 0),
          "ShareCrossMin": pct(min(x["crossings"] for x in k), 0), "ShareCrossMax": pct(max(x["crossings"] for x in k), 0),
          "ShareVolMin": pct(min(x["volume"] for x in k), 0), "ShareVolMax": pct(max(x["volume"] for x in k), 0),
          "VisJune": pct(t["06"]["ratio"], 0), "VisJuly": pct(t["07"]["ratio"], 0), "VisAugHalf": pct(t["08"]["ratio"], 0)}
    N |= {"GthreeFirst": pct(pd.read_csv(ROOT / "results/gate/brent_coverage.csv").share[0]), "GthreeSecond": pct(j["covered_share"])}
    # visibility
    e, l = vis[~vis.late], vis[vis.late]
    N |= {"VisEarly": pct(e.ratio.mean(), 0), "VisLate": pct(l.ratio.mean(), 0), "VisEarlyR": f(e.ratio.mean()), "VisLateR": f(l.ratio.mean()), "VisN": f"{len(vis)}",
          "VisNEarly": f"{len(e)}", "VisNLate": f"{len(l)}"}
    N |= {"ShareLateMin": pct(l.share.min(), 0), "ShareLateMax": pct(l.share.max(), 0)}
    w = pd.read_csv(ROOT / "data/derived/portwatch_hormuz.csv", index_col="date", parse_dates=True)
    base, war = w["2025-02-28":"2026-02-27"], w["2026-03-01":"2026-11-25"]
    N |= {"TankBase": f(base.n_tanker.mean(), 1), "TransitBase": f(base.n_total.mean(), 1), "MaxWeek": f(w.n_total.rolling(7).mean()["2026-03-08":"2026-11-25"].max(), 1),
          "TankLate": f(war["2026-08-01":].n_tanker.mean(), 1), "TankEarly": f(war[:"2026-07-31"].n_tanker.mean(), 1)}
    N |= {"TankPeak": f(war[:"2026-07-31"].n_tanker.rolling(7).mean().max(), 0), "ShareThreshold": f(100 * 60 / base.n_total.mean(), 0)}
    # FAVAR
    for n, k in (("political first", "One"), ("portwatch first", "Two"), ("odds before factors, political first", "Three"), ("odds before factors, portwatch first", "Four")):
        q = v["main"][n]
        for a, b in (("pol", "Pol"), ("pw", "Pw")):
            z = q[f"fevd_{a}"]
            i = q[f"irf_brent_{a}"]
            N |= {f"Var{k}{b}": pct(z["median"][9]), f"Var{k}{b}CI": f"{pct(z['lo90'][9])} to {pct(z['hi90'][9])}",
                  f"Irf{k}{b}": f(i["median"][9], 1), f"Irf{k}{b}CI": f"{f(i['lo90'][9], 1)} to {f(i['hi90'][9], 1)}"}
        N[f"Var{k}Prob"] = f(q["prob_h3"], 2)
        N[f"Var{k}ProbRev"] = f(1 - q["prob_h3"], 2)
    q = v["main"]["political first"]
    N |= {"VarDays": f"{v['meta']['days']}", "VarFilled": f"{v['meta']['filled_days']}", "VarPanel": f"{v['meta']['panel']}", "VarLambda": f(q["lam"], 2),
          "VarExplosive": f"{q['explosive']:,}", "VarDraws": f"{q['draws']:,}", "VarFactorShare": pct(sum(q["panel_share"]), 0)}
    lp = v["local_projections"]
    for a, b in (("pol", "Pol"), ("pw", "Pw")):
        N |= {f"Lp{b}": f(lp[a]["est"][9], 1), f"Lp{b}CI": f"{f(lp[a]['lo90'][9], 1)} to {f(lp[a]['hi90'][9], 1)}"}
    # forecasts
    T, F = c["table"], c["family"]
    N["FcTotalPass"] = f"{F['odds_help'] + F['portwatch_helps']}"
    N |= {"FcTests": f"{F['tests']}", "FcHalf": f"{F['tests'] // 2}", "FcOdds": f"{F['odds_help']}", "FcPw": f"{F['portwatch_helps']}", "FcOddsEvery": f"{F['odds_help_every']}",
          "FcPwEvery": f"{F['portwatch_helps_every']}", "FcBeatA": f"{F['beats_benchmark']['A']}", "FcBeatB": f"{F['beats_benchmark']['B']}", "FcBeatC": f"{F['beats_benchmark']['C']}",
          "FcModels": f"{len(T)}", "FcDaysOne": f"{T[0]['test_days']}", "FcDaysFive": f"{next(x for x in T if x['target'] == 'r5')['test_days']}",
          "FcMinP": p(min(min(x["B_vs_A"]["cw_p"], x["C_vs_B"]["cw_p"]) for x in T)), "FcMinHolm": p(min(min(x["B_vs_A"]["cw_p_holm"], x["C_vs_B"]["cw_p_holm"]) for x in T)),
          "FcBest": pct(max(max(x["r2_A"], x["r2_B"], x["r2_C"]) for x in T))}
    for tg, k in (("r1", "One"), ("r5", "Five"), ("abs1", "Abs")):
        d = [x[q]["detectable"] for x in T if x["target"] == tg for q in ("B_vs_A", "C_vs_B")]
        N |= {f"FcDetMin{k}": pct(min(d)), f"FcDetMax{k}": pct(max(d))}
        N[f"FcBest{k}"] = pct(max(max(x["r2_A"], x["r2_B"], x["r2_C"]) for x in T if x["target"] == tg))
    return N


if __name__ == "__main__":
    for k, x in numbers().items():
        print(f"{k:18s} {x}")
