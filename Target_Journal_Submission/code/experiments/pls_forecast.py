"""PLS in the revision (reviewers 1 and 2).

Part A  (`lv_stats`): the PLS ground truth uses 1-30 latent variables chosen by grouped 10-fold CV. Reviewer 1 asks why up to 30.
        The number selected is recorded for every ground-truth fit by re-running the identical random draws (the cap-30 PLS test
        MSE must reproduce the stored ground truth exactly, which is asserted), together with the test error under caps of 10, 15
        and 20 latent variables (the selected number is argmin of the same CV curve restricted to the cap).
Part B  (`pls_forecast`): reviewer 2 asks for forecasts of the ACTUAL PLS learning curve from the pilot only. For the first 10 pilots
        of split 0 (identical seeds) the pilot's own PLS cross-validated RMSECV (1-30 LVs, grouped 10-fold) is the anchor, and each
        ridge-based forecaster supplies the gain (its forecast at n minus its own pilot cross-validated error), so that
              PLS forecast(n) = log RMSECV_PLS(pilot) + [forecast_m(n) - log CV_ridge(pilot)] .
        'direct' uses the ridge forecast itself as the PLS forecast. The target is the stored expected PLS RMSEP at n.
"""
from __future__ import annotations

import os
import sys
import time

import numpy as np
import pandas as pd

from src.data.datasets import load_task, TASKS_FULL
from src.evaluation.forecast_experiment import task_seed
from src.models.ridge import PLSCV, pls1_coefs
from src.training.learning_curves import reps_for

CAPS = (10, 15, 20, 30)


def _pls_cv_curve(X, y, groups, max_comp=30, n_folds=10, seed=0):
    """Replicates PLSCV.fit; returns the CV sum-of-squares curve (per number of LVs) and the number of LVs available."""
    n = len(y)
    rng = np.random.default_rng(seed)
    g = np.arange(n) if groups is None else np.asarray(groups)
    ug = np.unique(g)
    folds = min(n_folds, len(ug))
    perm = rng.permutation(len(ug))
    fold_of_group = dict(zip(ug[perm], np.arange(len(ug)) % folds))
    fid = np.array([fold_of_group[v] for v in g])
    A = max(int(min(max_comp, n - n // folds - 2, X.shape[1])), 1)
    sse = np.zeros(A)
    for f in range(folds):
        tr = fid != f; te = ~tr
        B, xm, ym = pls1_coefs(X[tr], y[tr], A)
        pred = (X[te] - xm) @ B + ym
        k = pred.shape[1]
        sse[:k] += ((pred - y[te][:, None]) ** 2).sum(0)
        if k < A:
            sse[k:] += np.inf
    return sse, A


def lv_task(spec, cfg, paths):
    task = load_task(spec, paths["raw"], paths["cache"], prep=cfg.get("prep", "snv"))
    z = np.load(os.path.join(paths["raw_out"], f"truth_{task.name.replace(':', '__')}.npz"), allow_pickle=True)
    pool, test, tn, pls_stored = z["pool"], z["test"], z["n"], z["pls_mse"]
    seed = task_seed(task.name) + 1
    rng = np.random.default_rng(seed)
    X, y, g = task.X, task.y, task.groups
    Xte, yte = X[test], y[test]
    rows = []
    for ni, n in enumerate(tn):
        if n > len(pool):
            break
        R = reps_for(int(n))
        te_by_cap = {c: [] for c in CAPS}; nc_by_cap = {c: [] for c in CAPS}
        for r in range(R):
            sub = rng.choice(pool, int(n), replace=False)
            pseed = int(rng.integers(1 << 31))
            sse, A = _pls_cv_curve(X[sub], y[sub], g[sub], 30, 10, pseed)
            B, xm, ym = pls1_coefs(X[sub], y[sub], A)
            te = ((Xte - xm) @ B + ym - yte[:, None]) ** 2
            te = te.mean(0)                                         # test MSE for 1..A LVs
            for c in CAPS:
                k = int(np.argmin(sse[:min(c, A)])) + 1
                nc_by_cap[c].append(k); te_by_cap[c].append(te[k - 1])
        m30 = float(np.mean(te_by_cap[30]))
        assert np.isclose(m30, pls_stored[ni], rtol=1e-9), (task.name, n, m30, pls_stored[ni])      # reproduces the stored ground truth
        for c in CAPS:
            rows.append({"task": task.name, "n": int(n), "cap": c, "reps": R, "lv_mean": float(np.mean(nc_by_cap[c])),
                         "lv_median": float(np.median(nc_by_cap[c])), "lv_max": int(np.max(nc_by_cap[c])),
                         "share_at_cap": float(np.mean(np.array(nc_by_cap[c]) >= min(c, A))), "pls_mse": float(np.mean(te_by_cap[c])),
                         "log_rmse_ratio_vs_cap30": 0.5 * float(np.log(np.mean(te_by_cap[c]) / m30))})
    return rows


def run_lv(paths, cfg, jobs=2):
    from joblib import Parallel, delayed
    specs = [tuple(s) for s in TASKS_FULL if s[0] not in ("tablets", "cgl")]
    specs.sort(key=lambda s: 0 if (s[0] == "ossl" and s[1].startswith("KSSL")) else 1)
    res = Parallel(n_jobs=jobs, verbose=5)(delayed(lv_task)(s, cfg, paths) for s in specs)
    d = pd.DataFrame([r for rr in res for r in rr])
    d.to_csv(os.path.join(paths["tables"], "TR3_pls_latent_variables.csv"), index=False)
    return d


def pilot_pls_task(spec, cfg, paths):
    task = load_task(spec, paths["raw"], paths["cache"], prep=cfg.get("prep", "snv"))
    z = np.load(os.path.join(paths["raw_out"], f"truth_{task.name.replace(':', '__')}.npz"), allow_pickle=True)
    pool, tn = z["pool"], z["n"]
    base = task_seed(task.name)
    rows = []
    for n0 in (25, 50, 100, 200):
        if n0 * 2 > tn.max() or n0 >= len(pool) // 2:
            continue
        for s in range(10):
            pil = np.random.default_rng(base + 1000 * n0 + s).choice(pool, n0, replace=False)
            m = PLSCV(max_comp=30, n_folds=10, seed=base + 17 * s + n0).fit(task.X[pil], task.y[pil], task.groups[pil])
            rows.append({"task": task.name, "split": 0, "n0": n0, "pilot": s, "pls_cv_logrmse": 0.5 * float(np.log(m.cv_mse_)),
                         "pls_ncomp": m.n_comp_})
    return rows


def run_pilots(paths, cfg, jobs=2):
    from joblib import Parallel, delayed
    specs = [tuple(s) for s in TASKS_FULL if s[0] not in ("tablets", "cgl")]
    res = Parallel(n_jobs=jobs, verbose=5)(delayed(pilot_pls_task)(s, cfg, paths) for s in specs)
    d = pd.DataFrame([r for rr in res for r in rr])
    d.to_csv(os.path.join(paths["results"], "pls_pilot_anchors.csv"), index=False)
    return d


def evaluate_pls(paths):
    """PLS forecast evaluation (first 10 pilots, split 0, the 33 tasks with raw data).

    Truth: stored expected PLS log-RMSEP (`truth_pls_logrmse`). Anchored forecast: pilot PLS CV error + the method's own forecast gain
    (forecast_m(n) - CV_ridge(pilot)). Direct: the ridge forecast used as PLS forecast (what the first submission implicitly did).
    FLAT-PLS: no-improvement rule on the pilot PLS CV error. Output: tables/TR3b_pls_forecast.csv, tables/TR3c_pls_paired.csv."""
    from experiments.bayes_analysis import load_all, add_slope, paired, holm
    df = load_all(paths["raw_out"])
    df, _ = add_slope(df, paths["raw_out"])
    anc = pd.read_csv(os.path.join(paths["results"], "pls_pilot_anchors.csv"))
    tp = (df[df.method == "FLAT"].groupby(["task", "n0", "n"]).truth_pls_logrmse.first().rename("tpls").reset_index())
    d = df[(df.split == 0) & (df.pilot < 10) & (df.ratio >= 2)].drop(columns=["truth_pls_logrmse"], errors="ignore")
    d = d.merge(anc.drop(columns=["split"]), on=["task", "n0", "pilot"], how="inner").merge(tp, on=["task", "n0", "n"], how="left")
    t0 = tp.assign(ratio_n=tp.n / tp.n0)
    t0 = t0[t0.ratio_n == 1][["task", "n0", "tpls"]].rename(columns={"tpls": "t_pls_n0"})
    d = d.merge(t0, on=["task", "n0"], how="left").rename(columns={"tpls": "truth_pls_logrmse"})
    d["gain_fc_ridge"] = d.fc_logrmse - d.pilot_cv_logrmse
    d["fc_pls_anch"] = d.pls_cv_logrmse + d.gain_fc_ridge
    d["fc_pls_direct"] = d.fc_logrmse
    d["err_anch"] = d.fc_pls_anch - d.truth_pls_logrmse
    d["err_direct"] = d.fc_pls_direct - d.truth_pls_logrmse
    d["gain_true_pls"] = d.truth_pls_logrmse - d.t_pls_n0
    d["gain_err_anch"] = d.gain_fc_ridge - d.gain_true_pls
    meths = ["FLAT", "B-RPM", "B-RPM-LOFO", "SLOPE-T", "RPM", "IPL3", "WEI"]
    d = d[d.method.isin(meths)]
    L = d.assign(a_anch=d.err_anch.abs(), a_dir=d.err_direct.abs(), a_gain=d.gain_err_anch.abs())
    lvl = L.groupby(["task", "method"]).a_anch.mean().unstack()
    lvd = L.groupby(["task", "method"]).a_dir.mean().unstack()
    gn = L.groupby(["task", "method"]).a_gain.mean().unstack()
    bias = L.groupby(["task", "method"]).err_anch.mean().unstack()
    rows = []
    for m in meths:
        if m in lvl:
            rows.append({"method": m, "n_tasks": int(lvl[m].notna().sum()), "level_mae_anchored": lvl[m].mean(), "level_mae_direct": lvd[m].mean(),
                         "bias_anchored": bias[m].mean(), "gain_mae": gn[m].mean(), "level_median_anchored": lvl[m].median()})
    T = pd.DataFrame(rows); T.to_csv(os.path.join(paths["tables"], "TR3b_pls_forecast.csv"), index=False)
    out = []
    for ref, m, T_, nm in (("FLAT", "B-RPM", lvl, "level"), ("SLOPE-T", "B-RPM", lvl, "level"), ("FLAT", "B-RPM", gn, "gain"),
                           ("SLOPE-T", "B-RPM", gn, "gain"), ("IPL3", "B-RPM", lvl, "level"), ("RPM", "B-RPM", lvl, "level"),
                           ("B-RPM", "B-RPM", lvd, "level_direct_vs_anchored")):
        if ref not in T_ or m not in T_:
            continue
        if nm == "level_direct_vs_anchored":
            r = paired(lvl["B-RPM"].values, lvd["B-RPM"].values)       # positive = anchored better than direct
        else:
            r = paired(T_[m].values, T_[ref].values)
        out.append({"endpoint": nm, "method": m, "reference": ref, "mean_improvement": r["mean_diff"], "ci_lo": r["lo"], "ci_hi": r["hi"],
                    "p": r["p"], "wins": r["wins"], "n_tasks": r["n"]})
    P = pd.DataFrame(out); P.to_csv(os.path.join(paths["tables"], "TR3c_pls_paired.csv"), index=False)
    # coverage of B-RPM 80% band around the anchored PLS forecast (band half-widths from the ridge forecast)
    b = d[d.method == "B-RPM"].copy()
    b["lo"] = b.pls_cv_logrmse + (b.lo80 - b.pilot_cv_logrmse); b["hi"] = b.pls_cv_logrmse + (b.hi80 - b.pilot_cv_logrmse)
    cov = float(((b.truth_pls_logrmse >= b.lo) & (b.truth_pls_logrmse <= b.hi)).groupby(b.task).mean().mean())
    print(T.round(3).to_string()); print(P.round(4).to_string()); print("B-RPM 80% band coverage on PLS truth (task mean):", round(cov, 3))
    return T, P, cov


if __name__ == "__main__":
    import yaml
    HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg = yaml.safe_load(open(os.path.join(HERE, "config", "full.yaml")))
    root = os.path.abspath(os.path.join(HERE, ".."))
    paths = {"raw": os.path.abspath(os.path.join(HERE, cfg["raw_data_dir"])), "cache": os.path.join(HERE, "data", "cache"),
             "raw_out": os.path.join(root, "results", "raw"), "results": os.path.join(root, "results"), "tables": os.path.join(root, "tables")}
    what = sys.argv[1] if len(sys.argv) > 1 else "pilots"
    jobs = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    t0 = time.time()
    if what == "lv":
        run_lv(paths, cfg, jobs)
    elif what == "eval":
        evaluate_pls(paths)
    else:
        run_pilots(paths, cfg, jobs)
    print(f"{what} done in {time.time() - t0:.0f}s")


