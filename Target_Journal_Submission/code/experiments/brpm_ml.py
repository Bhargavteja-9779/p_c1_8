"""B-RPM-ML on the identical pilots of the main experiment (revision, reviewer 2): is the observability limit specific to the CV path?

First 10 pilots of split 0 per task and pilot size (identical seeds); tasks whose raw data are not reachable (tablets, CGL) are
omitted. Output: results/brpm_ml_forecasts.csv; summary in tables/TR2_brpm_ml.csv.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

from src.data.datasets import load_task, TASKS_FULL
from src.evaluation.forecast_experiment import task_seed
from src.models.bayes_ml import forecast_brpm_ml
from src.models.bayes_rpm import prior_from_table, precompute_horizons
from experiments.bayes import family_of_source
from experiments.refinement import alignment_table

N_PIL = 10


def ml_task(spec, cfg, paths, tab):
    task = load_task(spec, paths["raw"], paths["cache"], prep=cfg.get("prep", "snv"))
    z = np.load(os.path.join(paths["raw_out"], f"truth_{task.name.replace(':', '__')}.npz"), allow_pickle=True)
    pool = z["pool"]; tn = z["n"]; lam = z["lam"]; K = len(lam)
    src = tab.loc[tab.task == task.name, "source"].iloc[0]
    prior = prior_from_table(tab, exclude_sources=(src,))
    Xp = task.X[pool]; mean = Xp.mean(0)
    Vt = np.linalg.svd(Xp - mean, full_matrices=False)[2][:K]
    rows = []
    base = task_seed(task.name)
    for n0 in (25, 50, 100, 200):
        if n0 * 2 > tn.max() or n0 >= len(pool) // 2:
            continue
        hz = tn[tn >= n0]
        pre = precompute_horizons(lam, hz)
        for s in range(N_PIL):
            pil = np.random.default_rng(base + 1000 * n0 + s).choice(pool, n0, replace=False)
            Z = (task.X[pil] - mean) @ Vt.T
            f = forecast_brpm_ml(lam, Z, task.y[pil], hz, prior, pre)
            for i, n in enumerate(hz):
                rows.append({"task": task.name, "split": 0, "n0": n0, "pilot": s, "n": int(n), "fc_ml": float(f["point_logrmse"][i]),
                             "gain_sd_ml": float(f["gain_post_sd"][i]), "r_ml": f["r_post_mean"], "eta_ml": f["eta_post_mean"]})
    return rows


def run(paths, cfg, jobs=2):
    from joblib import Parallel, delayed
    tab = alignment_table(paths["raw_out"]); tab["family"] = [family_of_source(s) for s in tab.source]
    specs = [tuple(s) for s in TASKS_FULL if s[0] not in ("tablets", "cgl")]
    res = Parallel(n_jobs=jobs, verbose=5)(delayed(ml_task)(s, cfg, paths, tab) for s in specs)
    d = pd.DataFrame([r for rr in res for r in rr])
    d.to_csv(os.path.join(paths["results"], "brpm_ml_forecasts.csv"), index=False)
    return d


if __name__ == "__main__":
    import yaml
    os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg = yaml.safe_load(open(os.path.join(HERE, "config", "full.yaml")))
    root = os.path.abspath(os.path.join(HERE, ".."))
    paths = {"raw": os.path.abspath(os.path.join(HERE, cfg["raw_data_dir"])), "cache": os.path.join(HERE, "data", "cache"),
             "raw_out": os.path.join(root, "results", "raw"), "results": os.path.join(root, "results"), "tables": os.path.join(root, "tables")}
    run(paths, cfg, jobs=int(sys.argv[1]) if len(sys.argv) > 1 else 2)
