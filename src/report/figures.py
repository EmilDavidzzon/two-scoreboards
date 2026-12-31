"""Vector figures for the paper. Line style and marker carry the arm as well as colour, so they read in greyscale."""
from __future__ import annotations

import matplotlib

matplotlib.use("pdf")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.fetch.brent_spot import spot
from src.fetch.cache import ROOT
from src.fetch.portwatch import daily as portwatch_daily
from src.gate.coverage import panel
from src.model.daily import odds_index
from src.report.numbers import LOAD

OUT = ROOT / "report/generated"
INK, MUTED, RULE = "#18202b", "#5b6470", "#d6dbd4"
C = {"pol": "#2a5fa5", "pw": "#c7671a"}
NAME = {"pol": "Political contracts", "pw": "PortWatch contracts"}
EVENTS = [("2026-04-07", "Two-week\nceasefire"), ("2026-06-14", "US-Iran\nagreement"), ("2026-07-13", "Blockade return\nannounced")]
LABEL = {"wti": "WTI in place of Brent", "daily": "Daily steps", "lead_lag": "One lead and one lag", "limits": "Prices 0.05 to 0.95",
         "extra": "Ceasefire contracts added", "break_july": "Break on 1 July", "break_september": "Break on 1 September",
         "darkness": "Visibility ratio for Late", "jumps_kept": "Delivery-month jumps kept", "jumps_adjusted": "Delivery-month jumps adjusted",
         "start_only": "Usable at the start only"}
plt.rcParams.update({"font.family": "serif", "font.serif": ["STIXGeneral"], "mathtext.fontset": "cm", "font.size": 9,
                     "axes.edgecolor": MUTED, "axes.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK, "axes.grid": True, "grid.color": RULE, "grid.linewidth": 0.5,
                     "axes.axisbelow": True, "legend.frameon": False, "pdf.fonttype": 42, "savefig.bbox": "tight", "savefig.pad_inches": 0.03})


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf", metadata={"CreationDate": None, "ModDate": None, "Producer": None, "Creator": None})
    plt.close(fig)


def index_series() -> pd.DataFrame:
    """60-day probabilities in per cent at 00:00 UTC, no filling of gaps."""
    o = odds_index(panel())
    o = o["2026-03-10":"2026-11-26"]
    q = pd.DataFrame({k: 100 / (1 + np.exp(-o[k])) for k in ("pol", "pw")})
    q.index = q.index.tz_localize(None)
    return q.reindex(pd.date_range("2026-03-10", "2026-11-26", freq="B"))


def odds_and_brent():
    q, b = index_series(), spot()["2026-03-10":"2026-11-25"]
    fig, ax = plt.subplots(2, 1, figsize=(6.3, 4.3), sharex=True, height_ratios=[1.5, 1])
    ax[0].plot(q.index, q.pol, color=C["pol"], lw=1.6, label=NAME["pol"])
    ax[0].plot(q.index, q.pw, color=C["pw"], lw=1.6, ls=(0, (4, 1.5)), label=NAME["pw"])
    ax[0].set_ylabel("Probability within 60 days, %")
    ax[0].set_ylim(0, 128)
    ax[0].set_yticks(range(0, 101, 20))
    ax[0].legend(loc="upper right", bbox_to_anchor=(1.0, 0.93))
    ax[1].plot(b.index, b, color=INK, lw=1.3)
    ax[1].set_ylabel("Dated Brent, USD")
    top = ax[0].get_ylim()[1]
    for d, t in EVENTS:
        for a in ax:
            a.axvline(pd.Timestamp(d), color=MUTED, lw=0.7, ls=":")
        ax[0].text(pd.Timestamp(d) + pd.Timedelta(days=1.5), top * 0.995, t, fontsize=7, color=MUTED, va="top")
    for a in ax:
        a.axvspan(pd.Timestamp("2026-08-01"), pd.Timestamp("2026-11-26"), color=RULE, alpha=0.35, lw=0)
    ax[1].xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax[1].set_xlim(pd.Timestamp("2026-03-08"), pd.Timestamp("2026-11-27"))
    save(fig, "fig_odds")


def visibility():
    w = portwatch_daily().set_index("date").n_tanker
    v = pd.read_csv(ROOT / "results/gate/visibility.csv", parse_dates=["start", "end"])
    fig, ax = plt.subplots(figsize=(6.3, 2.9))
    s = w.rolling(7).mean()["2026-02-01":"2026-11-30"]
    ax.plot(s.index, s, color=INK, lw=1.4, label="Seen by PortWatch, 7-day average")
    st = {"IEA": ("-", "o"), "EIA": ("-", "s"), "Kpler": ("-", "^"), "Windward": ("-", "D")}
    for p_, g in v.groupby("publisher"):
        for i, r in enumerate(g.itertuples()):
            end, twin = r.end + pd.Timedelta(days=1), p_ == "IEA" and r.start == pd.Timestamp("2026-03-01")   # Kpler's March estimate lies on the IEA's
            ax.plot([r.start, end], [r.estimated] * 2, color=C["pw"], lw=2.2, solid_capstyle="butt")
            ax.plot([r.start + (end - r.start) * (0.25 if twin else 0.5)], [r.estimated], st[p_][1], color=C["pw"], ms=4.5, mec="white", mew=0.4, zorder=3,
                    label=f"Estimate, {p_}" if i == 0 else None)
    ax.set_ylabel("Tankers a day")
    ax.set_ylim(0)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.axvline(pd.Timestamp("2026-08-01"), color=MUTED, lw=0.8, ls="--")
    ax.text(pd.Timestamp("2026-08-03"), ax.get_ylim()[1] * 0.97, "1 August", fontsize=7.5, color=MUTED, va="top")
    ax.legend(loc="upper center", ncol=1, fontsize=7.5, bbox_to_anchor=(0.36, 1.02))
    save(fig, "fig_visibility")


def arms():
    a = LOAD("main")["arms"]
    fig, ax = plt.subplots(figsize=(6.3, 1.95))
    rows = [("political", "early", 3.2), ("portwatch", "early", 2.6), ("political", "late", 1.2), ("portwatch", "late", 0.6)]
    for arm, q, y in rows:
        k = "pol" if arm == "political" else "pw"
        e = a[arm][q]
        ax.plot([e["lo"], e["hi"]], [y, y], color=C[k], lw=2)
        ax.plot(e["est"], y, "o" if k == "pol" else "s", color=C[k], ms=7, mec="white", mew=1, label=NAME[k] if q == "early" else None)
    ax.axvline(0, color=INK, lw=0.8)
    ax.set_yticks([2.9, 0.9], ["Before 1 August", "From 1 August"])
    ax.tick_params(axis="y", length=0, labelcolor=INK)
    ax.grid(axis="y", visible=False)
    ax.set_ylim(0.1, 3.7)
    ax.set_xlabel("Change in log-odds per unit of volatility-scaled Brent return")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2)
    save(fig, "fig_arms")


def robust():
    m, r = LOAD("main"), LOAD("robustness")["variants"]
    rows = [("Main test", m["main"]), ("Matched version", m["matched"])] + [(LABEL[x["name"]], x) for x in r]
    fig, ax = plt.subplots(1, 2, figsize=(6.3, 3.6), sharey=True)
    y = np.arange(len(rows))[::-1]
    for a, (k, lo, hi, t) in zip(ax, (("theta1", "theta1_lo", "theta1_hi", "H1: average gap"), ("b2", "b2_lo", "b2_hi", "H2: change in the gap"))):
        for yy, (n, e) in zip(y, rows):
            a.plot([e[lo], e[hi]], [yy, yy], color=INK if n == "Main test" else MUTED, lw=2 if n == "Main test" else 1.3)
            a.plot(e[k], yy, "o", color=INK if n == "Main test" else MUTED, ms=5, mec="white", mew=0.8)
        a.axvline(0, color=INK, lw=0.8)
        a.set_title(t, fontsize=9, loc="left")
        a.grid(axis="y", visible=False)
        a.set_xlabel("Log-odds per unit of return")
    ax[0].set_yticks(y, [n for n, _ in rows])
    ax[0].tick_params(axis="y", length=0, labelcolor=INK)
    save(fig, "fig_robust")


def placebo():
    p = LOAD("robustness")["placebo"]
    d = pd.to_datetime(pd.Series(p["dates"]).str.replace("T", " ") + ":00")
    fig, ax = plt.subplots(figsize=(6.3, 2.3))
    ax.plot(d, p["b2"], "o", color=MUTED, ms=3.2, alpha=0.7, mew=0, label="Random date")
    ax.plot(pd.Timestamp("2026-08-01"), p["estimate"], "D", color=C["pw"], ms=8, mec="white", mew=1, label="1 August")
    ax.axhline(0, color=INK, lw=0.8)
    ax.set_ylabel("Change in the gap ($b_2$)")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2)
    save(fig, "fig_placebo")


def favar():
    v = LOAD("favar")["main"]
    names = [("political first", "Factors, political, PortWatch"), ("portwatch first", "Factors, PortWatch, political"),
             ("odds before factors, political first", "Political, PortWatch, factors"), ("odds before factors, portwatch first", "PortWatch, political, factors")]
    fig, ax = plt.subplots(figsize=(6.3, 2.7))
    for i, (n, lab) in enumerate(names):
        for k, off in (("pol", 0.14), ("pw", -0.14)):
            z = v[n][f"fevd_{k}"]
            y = len(names) - 1 - i + off
            ax.plot([100 * z["lo90"][9], 100 * z["hi90"][9]], [y, y], color=C[k], lw=1.1)
            ax.plot([100 * z["lo68"][9], 100 * z["hi68"][9]], [y, y], color=C[k], lw=3)
            ax.plot(100 * z["median"][9], y, "o" if k == "pol" else "s", color=C[k], ms=6, mec="white", mew=1, label=NAME[k] if i == 0 else None)
    ax.set_yticks(range(len(names)), [l for _, l in names][::-1])
    ax.tick_params(axis="y", length=0, labelcolor=INK)
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0)
    ax.set_xlabel("Share of Brent's 10-day forecast error variance, %")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2)
    save(fig, "fig_fevd")


def irfs():
    F = LOAD("favar")
    m, lp = F["main"]["political first"], F["local_projections"]
    fig, ax = plt.subplots(1, 2, figsize=(6.3, 2.6), sharey=True)
    h = np.arange(21)
    for a, k in zip(ax, ("pol", "pw")):
        z = m[f"irf_brent_{k}"]
        a.fill_between(h, z["lo90"], z["hi90"], color=C[k], alpha=0.15, lw=0)
        a.fill_between(h, z["lo68"], z["hi68"], color=C[k], alpha=0.25, lw=0)
        a.plot(h, z["median"], color=C[k], lw=1.7, label="FAVAR")
        a.plot(h, lp[k]["est"], color=INK, lw=1.1, ls="--", label="Local projection")
        a.axhline(0, color=INK, lw=0.7)
        a.set_title(f"Surprise in the {'political' if k == 'pol' else 'PortWatch'} odds", fontsize=9, loc="left")
        a.set_xlabel("Trading days")
        a.legend(loc="lower left", fontsize=7.5)
    ax[0].set_ylabel("Brent, %")
    save(fig, "fig_irf")


def forecasts():
    T = LOAD("forecast")["table"]
    tn = {"r1": "1-day return", "r5": "5-day return", "abs1": "Next-day absolute return"}
    ms = ["Ridge", "ElasticNet", "RandomForest", "HistGradientBoosting"]
    fig, ax = plt.subplots(1, 3, figsize=(6.3, 2.5), sharey=True)
    for a, (t, lab) in zip(ax, tn.items()):
        for i, name in enumerate(ms):
            r = next(x for x in T if x["target"] == t and x["model"] == name)
            for s, mk, c, off in (("A", "o", MUTED, .22), ("B", "o", C["pol"], 0), ("C", "s", C["pw"], -.22)):
                a.plot(100 * r[f"r2_{s}"], len(ms) - 1 - i + off, mk, color=c, ms=5, mec="white", mew=.7,
                       label={"A": "A: market", "B": "B: + political odds", "C": "C: + PortWatch odds"}[s] if i == 0 else None)
        a.axvline(0, color=INK, lw=0.8)
        a.set_title(lab, fontsize=8.5, loc="left")
        a.grid(axis="y", visible=False)
        a.set_xlabel("Out-of-sample $R^2$, %")
    ax[0].set_yticks(range(len(ms)), ["Boosting", "Random forest", "Elastic net", "Ridge"])
    ax[0].tick_params(axis="y", length=0, labelcolor=INK)
    h, l = ax[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.55, 0.98), ncol=3, fontsize=8)
    save(fig, "fig_forecast")


def all_figures():
    for g in (odds_and_brent, visibility, arms, robust, placebo, favar, irfs, forecasts):
        g()


if __name__ == "__main__":
    all_figures()
