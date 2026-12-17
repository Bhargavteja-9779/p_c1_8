import os
import sys

import numpy as np
from scipy.stats import multivariate_normal

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.models.bayes_ml import marginal_loglik_grid, forecast_brpm_ml, _centred_basis
from src.models.bayes_rpm import precompute_horizons, R_GRID, ETA_GRID


def _simulate(n0, K, r, eta, V, seed):
    rng = np.random.default_rng(seed)
    lam = np.arange(1, K + 1, dtype=float) ** -1.3
    Z = rng.normal(size=(n0, K)) * np.sqrt(lam)[None, :]
    w = (lam / lam.max()) ** r
    s = V * (1 - eta) * w / w.sum()
    gamma = rng.normal(size=K) * np.sqrt(s / lam)
    y = Z @ gamma + np.sqrt(V * eta) * rng.normal(size=n0) + 3.0
    return lam, Z, y


def test_profile_loglik_matches_direct_gaussian_density():
    lam, Z, y = _simulate(15, 60, 0.6, 0.2, 2.0, 0)
    rg = np.array([0.3, 0.6, 1.0]); eg = np.array([0.05, 0.2, 0.5])
    ll, lv = marginal_loglik_grid(lam, Z, y, rg, eg)
    n0 = len(y); C = _centred_basis(n0); yc = C.T @ (y - y.mean()); Zc = C.T @ Z
    for i, r in enumerate(rg):
        for j, e in enumerate(eg):
            w = (lam / lam.max()) ** r
            M = (Zc * (w / (lam * w.sum()))[None, :]) @ Zc.T
            V = np.exp(lv[i, j])
            direct = multivariate_normal(np.zeros(n0 - 1), V * ((1 - e) * M + e * np.eye(n0 - 1))).logpdf(yc)
            # the profiled log-likelihood equals the Gaussian log density at V = V_hat up to the constant -(m/2)(1 + log 2 pi)
            m = n0 - 1
            assert np.isclose(direct, ll[i, j] - 0.5 * m * (1 + np.log(2 * np.pi)), atol=1e-6)


def test_posterior_concentrates_near_truth_for_large_pilot():
    lam, Z, y = _simulate(120, 150, 0.6, 0.2, 2.0, 1)
    ll, lv = marginal_loglik_grid(lam, Z, y)
    i, j = np.unravel_index(np.argmax(ll), ll.shape)
    assert abs(R_GRID[i] - 0.6) < 0.5 and abs(ETA_GRID[j] - 0.2) < 0.15
    assert abs(np.exp(lv[i, j]) - 2.0) < 0.8


def test_forecast_runs_and_is_monotone_for_signal_dominated_task():
    lam, Z, y = _simulate(60, 150, 0.8, 0.1, 1.0, 2)
    pre = precompute_horizons(lam, np.array([60, 120, 240, 480]))
    f = forecast_brpm_ml(lam, Z, y, None, dict(m_r=0.6, s_r=0.3, m_e=-2.0, s_e=1.5), pre)
    assert np.all(np.isfinite(f["point_logrmse"])) and f["point_logrmse"][-1] < f["point_logrmse"][0]
