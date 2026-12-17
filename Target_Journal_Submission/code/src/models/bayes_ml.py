"""B-RPM-ML: Bayesian path matching with the marginal likelihood of the FULL labelled pilot instead of its CV path (revision).

Purpose (reviewer 2): Proposition 1 concerns the cross-validation path. Is the limit specific to that summary, or do the
pilot's labelled data carry the missing information? B-RPM-ML uses everything the pilot offers under the same structural
family: with mode scores Z = (X - mean) U (U: eigenvectors of the unlabelled spectra) and E gamma_k^2 = s_k / lam_k,
    y_c | X ~ N(0, V [ (1 - eta) M_r + eta I ]) ,    M_r = Z diag( w_k / (lam_k sum w) ) Z' ,  w_k = (lam_k/lam_1)^r,
on the (n0 - 1)-dimensional subspace orthogonal to the intercept. V is profiled out in closed form. Prior on (r, logit eta) and the
forecast of the deterministic-equivalent optimal risk are identical to B-RPM (bayes_rpm.py); only the likelihood differs.
"""
from __future__ import annotations

import numpy as np
from scipy.special import logit, logsumexp

from .bayes_rpm import R_GRID, ETA_GRID


def _centred_basis(n0):
    return np.linalg.qr(np.hstack([np.ones((n0, 1)), np.eye(n0)[:, : n0 - 1]]))[0][:, 1:]


def marginal_loglik_grid(lam, Z, y, r_grid=R_GRID, eta_grid=ETA_GRID):
    """Profile (V) log marginal likelihood on the (r, eta) grid and the profiled log V. Returns (loglik (R,E), logV (R,E))."""
    n0, K = Z.shape
    m = n0 - 1
    C = _centred_basis(n0)
    Zc = C.T @ Z
    yc = C.T @ (np.asarray(y, float) - np.mean(y))
    ll = np.empty((len(r_grid), len(eta_grid))); lv = np.empty_like(ll)
    for i, r in enumerate(r_grid):
        w = (lam / lam.max()) ** r
        A = (Zc * (w / (lam * w.sum()))[None, :]) @ Zc.T
        ev, U = np.linalg.eigh(0.5 * (A + A.T))
        ev = np.clip(ev, 0.0, None)
        c2 = (U.T @ yc) ** 2
        a = (1.0 - eta_grid)[:, None] * ev[None, :] + eta_grid[:, None]            # (E, m)
        Vh = np.sum(c2[None, :] / a, axis=1) / m
        ll[i] = -0.5 * m * np.log(Vh) - 0.5 * np.sum(np.log(a), axis=1)
        lv[i] = np.log(Vh)
    return ll, lv


def forecast_brpm_ml(lam, Z, y, ns, prior, pre, r_grid=R_GRID, eta_grid=ETA_GRID, temper=1.0):
    """Posterior-predictive point forecast (log RMSE at the horizons `ns`) and gain posterior sd. `pre` = precompute_horizons output."""
    ll, logV = marginal_loglik_grid(lam, Z, y, r_grid, eta_grid)
    lp_r = -0.5 * ((r_grid - prior["m_r"]) / prior["s_r"]) ** 2
    le = logit(eta_grid)
    lp_e = -0.5 * ((le - prior["m_e"]) / prior["s_e"]) ** 2
    logpost = temper * ll + np.add.outer(lp_r, lp_e)
    post = np.exp(logpost - logsumexp(logpost))
    P, Bn = pre
    H = P.shape[0]
    mean_lr = np.empty(H); lr_all = []
    for h in range(H):
        val = P[h][:, None, None] * (eta_grid[None, None, :] + (1 - eta_grid[None, None, :]) * Bn[h][:, :, None])
        rmin = np.min(val, axis=0)
        lr = 0.5 * (logV + np.log(rmin))
        lr_all.append(lr); mean_lr[h] = float(np.sum(post * lr))
    g_sd = np.empty(H)
    for h in range(H):
        g = lr_all[h] - lr_all[0]; mg = np.sum(post * g)
        g_sd[h] = float(np.sqrt(max(np.sum(post * (g - mg) ** 2), 0)))
    return {"point_logrmse": mean_lr, "gain_post_sd": g_sd, "post": post,
            "r_post_mean": float(post.sum(1) @ r_grid), "eta_post_mean": float(post.sum(0) @ eta_grid)}
