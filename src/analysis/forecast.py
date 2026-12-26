"""H4: scikit-learn forecasts of Brent with and without odds (section 9 of the preregistration)."""
from __future__ import annotations

import json
import os
import pickle
import warnings
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import ElasticNet, Ridge
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.analysis.common import SEED
from src.fetch.cache import ROOT
from src.model.daily import features, targets
from src.model.estimator import block_counts, holm
from src.model.forecast_tests import clark_west, detectable_gain, diebold_mariano

warnings.filterwarnings("ignore", category=ConvergenceWarning)
MIN_TRAIN, SWAPS = 90, 50
TARGETS = {"r1": 1, "r5": 5, "abs1": 1}
SETS = ("A", "B", "C")


def models():
    pipe = lambda m: Pipeline([("scale", StandardScaler()), ("model", m)])
    return {
        "Ridge": (pipe(Ridge()), {"model__alpha": [1, 10, 100, 1000]}),
        "ElasticNet": (pipe(ElasticNet(max_iter=5000)), {"model__alpha": [0.01, 0.1, 1], "model__l1_ratio": [0.2, 0.8]}),
        "RandomForest": (pipe(RandomForestRegressor(n_estimators=300, max_features=1 / 3, random_state=SEED)),
                         {"model__min_samples_leaf": [5, 20]}),
        "HistGradientBoosting": (pipe(HistGradientBoostingRegressor(max_depth=2, learning_rate=0.05, min_samples_leaf=10, random_state=SEED,
                                                                    early_stopping=False)), {"model__max_iter": [50, 150]}),
    }


def columns(groups, s):
    odds = {"A": (), "B": ("political odds",), "C": ("political odds", "PortWatch odds")}[s]
    return [c for g, cs in groups.items() for c in cs if g not in ("political odds", "PortWatch odds") or g in odds]


def walk(X, y, h, name, importance_groups=None, first=None):
    """Expanding window. At origin i the training rows are those whose target was known: j + h <= i."""
    est, grid = models()[name]
    X, y = np.asarray(X, float), np.asarray(y, float)
    start = MIN_TRAIN + h - 1 if first is None else first
    days = [i for i in range(start, len(y)) if np.isfinite(y[i])]
    rng = np.random.default_rng(SEED)
    pred, mean, imp = [], [], {g: [] for g in importance_groups or {}}
    for i in days:
        tr = np.arange(0, i - h + 1)
        tr = tr[np.isfinite(y[tr])]
        gs = GridSearchCV(est, grid, cv=TimeSeriesSplit(3, gap=h), scoring="neg_mean_squared_error").fit(X[tr], y[tr])
        p = gs.predict(X[[i]])[0]
        pred.append(p)
        mean.append(y[tr].mean())
        if importance_groups:
            other = rng.choice([j for j in days if j != i], SWAPS)
            for g, cols in importance_groups.items():
                Z = np.repeat(X[[i]], SWAPS, 0)
                Z[:, cols] = X[np.ix_(other, cols)]
                imp[g].append(np.mean((y[i] - gs.predict(Z)) ** 2) - (y[i] - p) ** 2)
    return dict(days=days, pred=np.array(pred), mean=np.array(mean), importance={g: np.array(v) for g, v in imp.items()})


def job(a):
    target, name, s, eligible = a
    f, groups = features(eligible)
    y = targets(f.index)[target]
    keep = f.notna().all(axis=1)
    f, y = f[keep], y[keep]
    cols = columns(groups, s)
    ig = {g: [cols.index(c) for c in cs] for g, cs in groups.items() if cs[0] in cols} if s == "C" and eligible else None
    r = walk(f[cols], y, TARGETS[target], name, ig)
    return a, dict(r, y=y.to_numpy()[r["days"]], dates=[f"{t:%Y-%m-%d}" for t in f.index[r["days"]]], rows=len(f))


def summarise(res, eligible):
    out, fam = [], []
    for target, h in TARGETS.items():
        for name in models():
            r = {s: res[(target, name, s, eligible)] for s in SETS}
            y = r["A"]["y"]
            assert r["A"]["dates"] == r["B"]["dates"] == r["C"]["dates"]
            bench = r["A"]["mean"] if target == "abs1" else np.zeros(len(y))
            row = dict(target=target, model=name, test_days=len(y), first=r["A"]["dates"][0], last=r["A"]["dates"][-1],
                       rmse_bench=float(np.sqrt(np.mean((y - bench) ** 2))))
            for s in SETS:
                row[f"r2_{s}"] = float(1 - np.sum((y - r[s]["pred"]) ** 2) / np.sum((y - bench) ** 2))
                row[f"cw_bench_{s}"] = clark_west(y, bench, r[s]["pred"], h)[1]
            for a, b in (("A", "B"), ("B", "C")):
                t, p = clark_west(y, r[a]["pred"], r[b]["pred"], h)
                td, pd_ = diebold_mariano(y, r[a]["pred"], r[b]["pred"], h)
                row[f"{b}_vs_{a}"] = dict(cw_t=t, cw_p=p, dm_t=td, dm_p=pd_, gain=row[f"r2_{b}"] - row[f"r2_{a}"],
                                          detectable=detectable_gain(y, r[a]["pred"], r[b]["pred"], bench, h))
                fam.append(row[f"{b}_vs_{a}"])
            out.append(row)
    for f, a in zip(fam, holm([f["cw_p"] for f in fam])):
        f["cw_p_holm"] = float(a)
    return out


def importance(res):
    out = []
    for target in TARGETS:
        for name in models():
            r = res[(target, name, "C", True)]
            mse = np.mean((r["y"] - r["pred"]) ** 2)
            c = block_counts(len(r["y"]), 1999, 10, np.random.default_rng(SEED)) / len(r["y"])
            for g, v in r["importance"].items():
                lo, hi = np.quantile(c @ v, [0.025, 0.975]) / mse
                out.append(dict(target=target, model=name, group=g, increase=float(v.mean() / mse), lo=float(lo), hi=float(hi)))
    return out


if __name__ == "__main__":
    jobs = [(t, m, s, e) for m in ("RandomForest", "HistGradientBoosting", "ElasticNet", "Ridge") for t in TARGETS for s in SETS for e in (True, False)]
    with ProcessPoolExecutor(9) as ex:
        res = dict(ex.map(job, jobs))
    (ROOT / "data/raw/forecast_results.pkl").write_bytes(pickle.dumps(res))
    main, every = summarise(res, True), summarise(res, False)
    b = [r["B_vs_A"]["cw_p_holm"] < 0.05 for r in main]
    c = [r["C_vs_B"]["cw_p_holm"] < 0.05 for r in main]
    out = dict(meta=dict(min_train=MIN_TRAIN, rows=res[jobs[0]]["rows"]), table=main, every_contract=every, importance=importance(res),
               family=dict(tests=len(b) + len(c), odds_help=int(sum(b)), portwatch_helps=int(sum(c)),
                           odds_help_every=int(sum(r["B_vs_A"]["cw_p_holm"] < 0.05 for r in every)),
                           portwatch_helps_every=int(sum(r["C_vs_B"]["cw_p_holm"] < 0.05 for r in every)),
                           beats_benchmark={s: int(sum(r[f"r2_{s}"] > 0 for r in main)) for s in SETS}))
    preds = {"|".join(map(str, k[:3])): dict(dates=v["dates"], y=v["y"].round(5).tolist(), pred=v["pred"].round(5).tolist()) for k, v in res.items() if k[3]}
    (ROOT / "data/raw/forecast_paths.json").write_text(json.dumps(preds))      # holds realised returns, so it is not committed
    (ROOT / "results/forecast.json").write_text(json.dumps(out, indent=1))
    print(out["family"], out["meta"])
    for lab, t in (("volume rule", main), ("every contract", every)):
        print(lab)
        print(pd.DataFrame([{k: r[k] for k in ("target", "model", "test_days", "first", "last", "r2_A", "r2_B", "r2_C")} |
                            {f"{q} {k}": r[q][k] for q in ("B_vs_A", "C_vs_B") for k in ("cw_p", "cw_p_holm", "dm_p", "detectable")} for r in t]).round(3).to_string())
