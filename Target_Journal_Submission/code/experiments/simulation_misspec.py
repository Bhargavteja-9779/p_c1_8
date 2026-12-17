"""Scatter-dominated and band-limited signal simulations (revision, reviewer 1).

Reviewer 1: the largest spectral variance need not be the most useful; scatter, particle size or temperature may dominate the leading
modes while the chemistry lives in small variations. The generating models below violate the power-law-alignment assumption of B-RPM
in exactly that way. Gaussian design, p = 150, lam_k = k^-1.6, Monte-Carlo ground truth (30 repetitions, 4000 test samples).

  ref      signal power E[s_k] ~ lam_k^0.5 in every mode (the reference scenario of the first submission)
  scatter  the first 3 modes carry 30 x their variance and no signal (pure nuisance); signal power ~ lam_k^0.5 elsewhere
  band     signal only in modes 15-60 (power ~ lam_k^0.5 there), none elsewhere
  both     scatter and band together
  anti     signal power ~ lam_k^-0.5 (weakest modes carry most of the signal; r < 0)
  tail     scatter in the first 3 modes and the signal confined to modes 60-150 (a stress test: the chemistry lives only in the faintest variation)

B-RPM uses the real-data prior (all 38 large-sample fits); B-RPM-flat uses a flat prior. Metrics: error of the log-RMSEP forecast at 4n0
and 16n0, error of the gain (forecast minus pilot CV error against truth minus truth at n0), coverage of the 80 % predictive band and of
the prior-free compatible set. Output: results/simulation_misspec_raw.csv, tables/TR5_misspec_summary.csv.
"""
from __future__ import annotations

import json
import os
import time

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from src.models.theory import DEFAULT_MU_REL
from src.models.ridge import RidgeCV, ridge_cv_path
from src.models.bayes_rpm import fit_forecast_brpm

P = 150
SCEN = {"ref": dict(r=0.5, scatter=False, band=None), "scatter": dict(r=0.5, scatter=True, band=None),
        "band": dict(r=0.5, scatter=False, band=(15, 60)), "both": dict(r=0.5, scatter=True, band=(15, 60)),
        "anti": dict(r=-0.5, scatter=False, band=None), "tail": dict(r=0.5, scatter=True, band=(60, 150))}


def _make(kind, noise_frac, seed):
    spec = SCEN[kind]
    rng = np.random.default_rng(seed)
    lam = np.arange(1, P + 1, dtype=float) ** -1.6
    if spec["scatter"]:
        lam = lam.copy(); lam[:3] *= 30.0
    U = np.linalg.qr(rng.normal(size=(P, P)))[0]
    b = rng.normal(size=P) * np.sqrt(np.arange(1, P + 1, dtype=float) ** (-1.6 * (spec["r"] - 1)))      # E[s_k] = lam0_k^r with lam0 = k^-1.6
    mask = np.ones(P, bool)
    if spec["scatter"]:
        mask[:3] = False
    if spec["band"]:
        lo, hi = spec["band"]; mask &= (np.arange(1, P + 1) >= lo) & (np.arange(1, P + 1) <= hi)
    b = b * mask
    signal = float(np.sum(lam * b ** 2))
    sigma2 = noise_frac / (1 - noise_frac) * signal
    return lam, U * np.sqrt(lam), U @ b, sigma2


def _draw(A, beta, sigma2, n, rng):
    X = rng.normal(size=(n, A.shape[0])) @ A.T
    return X, X @ beta + np.sqrt(sigma2) * rng.normal(size=n)


def _scenario(kind, noise_frac, n0_list, n_pilots, seed, prior, reps=30):
    lam, A, beta, sigma2 = _make(kind, noise_frac, seed)
    rng = np.random.default_rng(seed + 1)
    Xt, yt = _draw(A, beta, sigma2, 4000, rng)
    mus = DEFAULT_MU_REL * lam.max()
    truth = {}
    for n in sorted({m * n0 for n0 in n0_list for m in (1, 4, 16)}):
        errs = []
        for _ in range(reps):
            X, y = _draw(A, beta, sigma2, n, rng)
            errs.append(np.mean((RidgeCV(mus).fit(X, y).predict(Xt) - yt) ** 2))
        truth[n] = 0.5 * np.log(float(np.mean(errs)))
    rows = []
    for n0 in n0_list:
        hz = np.array([4 * n0, 16 * n0])
        for s in range(n_pilots):
            prng = np.random.default_rng(seed * 1000 + n0 * 10 + s)
            X0, y0 = _draw(A, beta, sigma2, n0, prng)
            e, v = ridge_cv_path(X0, y0, mus, return_var=True); j = int(np.argmin(e))
            cv = 0.5 * np.log(e[j])
            res = {}
            for nm, pr in (("B-RPM", prior), ("B-RPM-flat", dict(prior, s_r=np.inf, s_e=np.inf))):
                f = fit_forecast_brpm(lam, e, n0 - 1, hz, pr, v[j])
                res[nm] = (f["point_logrmse"], f["bands"][0.8], f["id_lo"], f["id_hi"], f["post"]["r_post_mean"])
            res["FLAT"] = (np.full(2, cv), None, None, None, np.nan)
            for nm, (fc, band, il, ih, rpm) in res.items():
                for i, n in enumerate(hz):
                    rows.append({"scenario": kind, "noise_frac": noise_frac, "n0": n0, "pilot": s, "method": nm, "n": int(n),
                                 "lvl_err": float(fc[i] - truth[n]), "gain_err": float((fc[i] - cv) - (truth[n] - truth[n0])),
                                 "gain_true": float(truth[n] - truth[n0]),
                                 "cov80": np.nan if band is None else float(band[0][i] <= truth[n] <= band[1][i]),
                                 "id_cov": np.nan if il is None else float(il[i] <= truth[n] <= ih[i]),
                                 "id_width": np.nan if il is None else float(np.exp(ih[i] - il[i])), "r_post": rpm})
    return rows


def run(paths, jobs=4, n_pilots=30):
    from experiments.bayes import family_of_source
    from experiments.refinement import alignment_table
    from src.models.bayes_rpm import prior_from_table
    tab = alignment_table(paths["raw_out"]); tab["family"] = [family_of_source(s) for s in tab.source]
    prior = prior_from_table(tab)
    jobs_l = [(k, nf) for k in SCEN for nf in (0.1, 0.3)]
    t0 = time.time()
    res = Parallel(n_jobs=jobs, verbose=5)(delayed(_scenario)(k, nf, (30, 60, 120), n_pilots, 101 + i, prior) for i, (k, nf) in enumerate(jobs_l))
    d = pd.DataFrame([r for rr in res for r in rr]); d["prior"] = json.dumps(prior)
    d.to_csv(os.path.join(paths["results"], "simulation_misspec_raw.csv"), index=False)
    print(f"done in {time.time() - t0:.0f}s")
    return d


def summarise(paths):
    d = pd.read_csv(os.path.join(paths["results"], "simulation_misspec_raw.csv"))
    g = d.groupby(["scenario", "method"]).agg(level_mae=("lvl_err", lambda x: x.abs().mean()), level_bias=("lvl_err", "mean"),
                                              gain_mae=("gain_err", lambda x: x.abs().mean()), gain_true=("gain_true", "mean"),
                                              cov80=("cov80", "mean"), compat_cov=("id_cov", "mean"), compat_width=("id_width", "median"),
                                              r_post=("r_post", "mean")).reset_index()
    g.to_csv(os.path.join(paths["tables"], "TR5_misspec_summary.csv"), index=False)
    print(g.round(3).to_string())
    return g


if __name__ == "__main__":
    import sys
    HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); root = os.path.abspath(os.path.join(HERE, ".."))
    paths = {"raw_out": os.path.join(root, "results", "raw"), "results": os.path.join(root, "results"), "tables": os.path.join(root, "tables")}
    if len(sys.argv) > 1 and sys.argv[1] == "summ":
        summarise(paths)
    else:
        run(paths, jobs=4); summarise(paths)
