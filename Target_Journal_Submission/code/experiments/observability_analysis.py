"""Observability numerics for the revised Section 2.4 / 4.3 (reviewers 1 and 2).

For every task (large-sample fit: alignment exponent r and noise fraction eta of the full-pool path; eigen-spectrum of the pool)
and pilot size n0:
  * graded detectability: share of the target power that the pilot attributes to noise, sum_k s_k (kappa0/(lam_k+kappa0))^2 / sum s_k
    (soft version of "hidden below the horizon");
  * the alternative model that re-assigns weak-mode power to noise until its expected path lies at Mahalanobis distance D
    (B-RPM likelihood, V profiled, empirical path variance s2) from the true model's, the share of the signal power re-assigned,
    the resulting difference of the two models' forecasts of log RMSEP at n = 4, 8, 16 n0, and the two-point lower bound
    (delta/2)(1 - TV) for any forecaster that uses the pilot's regularisation path;
  * the same pair at the level of the full pilot data (labelled pilot design X0, Gaussian-coefficient model): KL divergence between
    the distributions of the pilot's reference values and the resulting data-level bound.
Real pilots (identical seeds to the main experiment) are used where the raw data are available; Gaussian designs with the pool
spectrum otherwise and as a cross-check.
"""
from __future__ import annotations

import glob
import json
import os
import sys

import numpy as np
import pandas as pd

from src.models.observability import (model_from_fit, kappa0_of, N_of, d_mode, pair_at_distance, forecast_gap, tv_gauss,
                                      two_point_bound, kl_gaussian_data, tv_from_kl)

N0S = (25, 50, 100, 200)
RATIOS = (4, 8, 16)
DS = (0.5, 1.0, 1.5, 2.0, 3.0)
N_DRAWS = 6


def _path_var(raw_dir, task):
    f = os.path.join(raw_dir, f"forecasts_bayes_{task.replace(':', '__')}.csv")
    d = pd.read_csv(f, usecols=["n0", "method", "n", "s2"])
    d = d[(d.method == "B-RPM") & (d.n == d.n0)]
    return d.groupby("n0").s2.median().to_dict()


def _real_pilot_scores(spec, paths, cfg, truth, n0, n_pil, lam):
    from src.data.datasets import load_task
    from src.evaluation.forecast_experiment import task_seed
    task = load_task(spec, paths["raw"], paths["cache"], prep=cfg.get("prep", "snv"))
    pool = truth["pool"]
    Xp = task.X[pool]
    mean = Xp.mean(0)
    _, S, Vt = np.linalg.svd(Xp - mean, full_matrices=False)
    K = len(lam)
    out = []
    base = task_seed(task.name)
    for s in range(n_pil):
        rng = np.random.default_rng(base + 1000 * n0 + s)
        pil = rng.choice(pool, n0, replace=False)
        out.append((task.X[pil] - mean) @ Vt[:K].T)
    return out


def _kl_min_scale(Z, lam, s, sig, s_a, sg_a):
    """KL(P_true || P_alt) minimised over a common scale c of the alternative's (s', sigma'^2) (level nuisance)."""
    from scipy.optimize import minimize_scalar
    f = lambda lc: kl_gaussian_data(Z, lam, s, sig, s_a, sg_a, scale_alt=float(np.exp(lc)))
    r = minimize_scalar(f, bounds=(-1.0, 1.0), method="bounded", options={"xatol": 1e-3})
    return float(r.fun), float(np.exp(r.x))


def run(paths, cfg):
    from src.data.datasets import TASKS_FULL, load_task
    from src.evaluation.forecast_experiment import task_seed
    al = pd.read_csv(os.path.join(paths["results"], "alignment_exponents.csv"))
    specs = {}
    for sp in map(tuple, TASKS_FULL):
        nm = {"ossl": f"{sp[1]}:{sp[2]}", "mango": f"Mango:{sp[2]}", "diesel": f"Diesel:{sp[2]}", "tablets": f"Tablets:{sp[2]}",
              "tecator": f"Tecator:{sp[2]}", "cgl": f"CGL:{sp[2]}"}[sp[0]]
        specs[nm] = sp
    rows = []
    for _, a in al.iterrows():
        t = a.task
        z = np.load(os.path.join(paths["raw_out"], f"truth_{t.replace(':', '__')}.npz"), allow_pickle=True)
        truth = {k: z[k] for k in z.files}
        lam = truth["lam"]; s, sig = model_from_fit(lam, float(a.r_full_pool), float(a.noise_frac_full_pool))
        s2s = _path_var(paths["raw_out"], t)
        K = len(lam)
        task = Vt = mean = None
        if specs[t][0] not in ("tablets", "cgl"):
            task = load_task(specs[t], paths["raw"], paths["cache"], prep=cfg.get("prep", "snv"))
            Xp = task.X[truth["pool"]]; mean = Xp.mean(0)
            Vt = np.linalg.svd(Xp - mean, full_matrices=False)[2][:K]
        for n0 in N0S:
            if n0 + 2 >= K:
                continue
            k0 = kappa0_of(lam, n0)
            Nk0 = float(N_of(lam, s, sig, k0)[0])
            sig_share = float(np.sum(s * (k0 / (lam + k0)) ** 2) / np.sum(s))
            hidden_share = float(np.sum(s * (k0 / (lam + k0)) ** 2) / Nk0)
            s2 = float(s2s.get(n0, 2.0 / n0))
            Zr = []
            if task is not None:
                base = task_seed(task.name)
                for sidx in range(N_DRAWS):
                    pil = np.random.default_rng(base + 1000 * n0 + sidx).choice(truth["pool"], n0, replace=False)
                    Zr.append((task.X[pil] - mean) @ Vt.T)
            rng = np.random.default_rng(12345 + n0)
            Zg = [rng.normal(size=(n0, K)) * np.sqrt(lam)[None, :] for _ in range(N_DRAWS)]
            for Dt in DS:
                pr = pair_at_distance(lam, s, sig, n0, float(n0), s2, D_target=Dt)
                tvp = tv_gauss(pr["D"])
                if Dt == 1.0:                       # data-level divergence only for the reference distance (cost)
                    kg = [_kl_min_scale(Zi, lam, s, sig, pr["s_alt"], pr["sigma2_alt"])[0] for Zi in Zg[:4]]
                    kr = [_kl_min_scale(Zi, lam, s, sig, pr["s_alt"], pr["sigma2_alt"])[0] for Zi in Zr[:4]] if Zr else [np.nan]
                else:
                    kg = kr = [np.nan]
                for rt in RATIOS:
                    delta = forecast_gap(lam, s, sig, pr["s_alt"], pr["sigma2_alt"], pr["dbar"], rt * n0)
                    rows.append({"task": t, "family": a.family, "source": a.source, "n0": n0, "ratio": rt, "D_target": Dt,
                                 "kappa0_rel": k0 / lam.max(), "s2_path": s2, "signal_seen_as_noise": sig_share,
                                 "hidden_share": hidden_share, "D": pr["D"], "beta_rel_tolerance": pr["beta"],
                                 "share_signal_reassigned": pr["share_reassigned"], "delta_gain": delta,
                                 "tv_path": tvp, "bound_path": two_point_bound(delta, tvp),
                                 "kl_data_gauss": float(np.nanmedian(kg)), "kl_data_real": float(np.nanmedian(kr))})
    d = pd.DataFrame(rows)
    os.makedirs(paths["tables"], exist_ok=True)
    d.to_csv(os.path.join(paths["tables"], "TR1_observability_pairs.csv"), index=False)
    return d


def summarise(d):
    best = d.loc[d.groupby(["task", "n0", "ratio"]).bound_path.idxmax()]
    b8 = best[best.ratio == 8]
    d1 = d[(d.D_target == 1.0) & (d.ratio == 8)]
    g = d1.groupby("n0"); gb = b8.groupby("n0")
    return pd.DataFrame({
        "signal_seen_as_noise": g.signal_seen_as_noise.median(), "hidden_share": g.hidden_share.median(),
        "share_reassigned_D1": g.share_signal_reassigned.median(), "delta_gain_D1": g.delta_gain.median(),
        "bound_path_D1": g.bound_path.median(), "bound_path_best": gb.bound_path.median(), "D_best": gb.D_target.median(),
        "kl_gauss_D1": g.kl_data_gauss.median(), "kl_real_D1": g.kl_data_real.median(), "n_tasks": g.task.nunique()})


if __name__ == "__main__":
    import yaml
    os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg = yaml.safe_load(open(os.path.join(HERE, "config", "full.yaml")))
    root = os.path.abspath(os.path.join(HERE, ".."))
    paths = {"raw": os.path.abspath(os.path.join(HERE, cfg["raw_data_dir"])), "cache": os.path.join(HERE, "data", "cache"),
             "raw_out": os.path.join(root, "results", "raw"), "results": os.path.join(root, "results"), "tables": os.path.join(root, "tables")}
    d = run(paths, cfg)
    pd.set_option("display.width", 220); pd.set_option("display.max_columns", 30)
    print(summarise(d).round(3))
