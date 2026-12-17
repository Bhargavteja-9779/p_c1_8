"""Sequential calibration campaign with nested calibration sets (revision, reviewer 2).

Why: the first campaign case study (Section 4.7 of version 1) drew independent pilots and set targets from the true
RMSEP at the largest size (always attainable). Here a campaign is simulated as a laboratory experiences it:

  * a random ordering of the pool defines NESTED calibration sets S_n (first n samples); measuring more reference values
    extends the existing set;
  * accuracy targets are specified INDEPENDENTLY of the data as required RPD = SD(y)/RMSEP, so some are attainable and
    some are not (the analyst cannot know);
  * the analyst sees only the leave-one-group-out cross-validated RMSEP of the current set (and forecasts from it); success is
    judged by the realised RMSEP of the final calibration on a held-out, group-disjoint test set.

Stage 1 (this file, `precompute`): for every task and campaign, for every size on a sqrt(2) grid, store the CV RMSEP of S_n,
the realised test RMSEP of the ridge fitted to S_n and the B-RPM forecast (mean and 80 % half-width on the log-RMSEP scale)
from S_n for all larger grid sizes, with a leave-one-source-out (LOSO) and a leave-one-family-out (LOFO) prior.
Stage 2 (`sequential_analysis.py`): policies are simulated on these tables.
"""
from __future__ import annotations

import os
import sys
import time

import numpy as np
import pandas as pd

from src.data.datasets import load_task, TASKS_FULL
from src.evaluation.forecast_experiment import run_truth, task_seed
from src.models.bayes_rpm import fit_forecast_brpm, prior_from_table, precompute_horizons
from src.models.ridge import ridge_cv_path
from src.models.theory import DEFAULT_MU_REL
from experiments.bayes import family_of_source
from experiments.refinement import alignment_table

GRID = np.array([25, 35, 50, 71, 100, 141, 200, 283, 400, 566, 800, 1131, 1600, 2263, 3200, 4525, 6400])
N_CAMPAIGNS = 20
MIN_BUDGET = 800


def _ridge_stage(Xs, ys, gs, Xte, yte, mus):
    """LOGO-CV path (with delta-method variance), test MSE for every penalty and the CV-selected index."""
    n = len(ys)
    e, v = ridge_cv_path(Xs, ys, mus, groups=gs, return_var=True)
    j = int(np.nanargmin(e))
    xm, ym = Xs.mean(0), ys.mean()
    U, S, Vt = np.linalg.svd(Xs - xm, full_matrices=False)
    uy = U.T @ (ys - ym)
    d = S / (S ** 2 + n * mus[j])
    b = (d * uy) @ Vt
    te = float(np.mean(((Xte - xm) @ b + ym - yte) ** 2))
    return e, v, j, te


def precompute_task(spec, cfg, paths, tab, out_dir, force=False):
    task = load_task(spec, paths["raw"], paths["cache"], prep=cfg.get("prep", "snv"))
    out = os.path.join(out_dir, f"seq_{task.name.replace(':', '__')}.npz")
    if os.path.exists(out) and not force:
        return task.name, 0.0
    t0 = time.time()
    truth = run_truth(task, paths["raw_out"], with_pls=True, split=0)
    pool, test = truth["pool"], truth["test"]
    B = int(np.max(truth["n"]))
    if B < MIN_BUDGET:
        return task.name, -1.0
    grid = GRID[(GRID <= B) & (GRID <= len(pool))]
    lam = truth["lam"]; mus = DEFAULT_MU_REL * lam.max()
    src = tab.loc[tab.task == task.name, "source"].iloc[0]; fam = family_of_source(src)
    pri = {"loso": prior_from_table(tab, exclude_sources=(src,)), "lofo": prior_from_table(tab, exclude_families=(fam,))}
    pre = precompute_horizons(lam, grid)
    X, y, g = task.X, task.y, task.groups
    Xte, yte = X[test], y[test]
    G = len(grid)
    cv = np.full((N_CAMPAIGNS, G), np.nan); te = np.full((N_CAMPAIGNS, G), np.nan)
    fc = {k: np.full((N_CAMPAIGNS, G, G), np.nan) for k in pri}; sd = {k: np.full((N_CAMPAIGNS, G, G), np.nan) for k in pri}
    for c in range(N_CAMPAIGNS):
        rng = np.random.default_rng(task_seed(task.name) + 424242 + c)
        order = rng.permutation(pool)
        for i, n in enumerate(grid):
            S = order[:n]
            e, v, j, tmse = _ridge_stage(X[S], y[S], g[S], Xte, yte, mus)
            cv[c, i] = 0.5 * np.log(e[j]); te[c, i] = 0.5 * np.log(tmse)
            if i == G - 1:
                continue
            gsz = float(np.mean(np.unique(g[S], return_counts=True)[1]))
            hz = grid[i + 1:]
            pre_i = (pre[0][i + 1:], pre[1][i + 1:])
            for k, pr in pri.items():
                f = fit_forecast_brpm(lam, e, n - gsz, hz, pr, v[j], m_eff=2.0, pre=pre_i)
                lo, hi = f["bands"][0.8]
                fc[k][c, i, i + 1:] = f["point_logrmse"]; sd[k][c, i, i + 1:] = (hi - lo) / 2.5631
    # expected truth curve (stored ground truth) interpolated on the grid (log-log)
    tn = np.array(truth["n"], float); tl = 0.5 * np.log(np.array(truth["ridge_mse"], float))
    exp_truth = np.interp(np.log(grid), np.log(tn), tl)
    np.savez_compressed(out, grid=grid, cv=cv, te=te, fc_loso=fc["loso"], sd_loso=sd["loso"], fc_lofo=fc["lofo"], sd_lofo=sd["lofo"],
                        exp_truth=exp_truth, sd_y=float(np.sqrt(truth["var_pool"])), source=src, family=fam, B=B,
                        prior_loso=str(pri["loso"]), prior_lofo=str(pri["lofo"]))
    return task.name, time.time() - t0


def run_precompute(cfg, paths, jobs=4, force=False):
    from joblib import Parallel, delayed
    out_dir = os.path.join(paths["results"], "sequential"); os.makedirs(out_dir, exist_ok=True)
    tab = alignment_table(paths["raw_out"]); tab["family"] = [family_of_source(s) for s in tab.source]
    big = [s for s in map(tuple, TASKS_FULL) if s[0] in ("ossl", "mango") and not (s[0] == "ossl" and s[1].startswith("AfSIS") and False)]
    # biggest (KSSL, 6400) first for load balance
    big.sort(key=lambda s: 0 if (s[0] == "ossl" and s[1].startswith("KSSL")) else 1)
    res = Parallel(n_jobs=jobs, verbose=5)(delayed(precompute_task)(s, cfg, paths, tab, out_dir, force) for s in big)
    for r in res:
        print(r)


if __name__ == "__main__":
    import yaml
    os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg = yaml.safe_load(open(os.path.join(HERE, "config", "full.yaml")))
    root = os.path.abspath(os.path.join(HERE, ".."))
    out_root = os.path.join(root, "results")
    paths = {"raw": os.path.abspath(os.path.join(HERE, cfg["raw_data_dir"])), "cache": os.path.join(HERE, "data", "cache"),
             "raw_out": os.path.join(out_root, "raw"), "results": out_root}
    run_precompute(cfg, paths, jobs=int(sys.argv[1]) if len(sys.argv) > 1 else 4)
