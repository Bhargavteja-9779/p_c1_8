"""Tests of the quantitative observability results (revised Propositions 1-3)."""
import os
import sys

import numpy as np
from scipy.stats import multivariate_normal

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.models.observability import (d_mode, N_of, model_from_fit, kappa0_of, reassign_tail, pair_at_distance, path_distance,
                                      forecast_gap, tv_gauss, two_point_bound, kl_gaussian_data, tv_from_kl)
from src.models.theory import solve_kappa

LAM = np.arange(1, 121, dtype=float) ** -1.6


def test_exact_identity_noise_reassignment():
    rng = np.random.default_rng(0)
    s, sig = model_from_fit(LAM, 0.5, 0.1)
    rho = rng.uniform(0, 1, len(LAM))
    s2 = (1 - rho) * s; sg2 = sig + np.sum(rho * s)
    kap = np.logspace(-6, 0, 25)
    lhs = N_of(LAM, s2, sg2, kap) - N_of(LAM, s, sig, kap)
    rhs = np.array([np.sum(rho * s * d_mode(LAM, k)) for k in kap])
    assert np.allclose(lhs, rhs, rtol=1e-12, atol=1e-15)


def test_d_mode_properties():
    kap = np.logspace(-8, 2, 200)
    for l in (1e-6, 1e-3, 0.1, 1.0, 50.0):
        d = d_mode(l, kap)
        assert np.all(d > 0) and np.all(d <= 1 + 1e-12)
        assert np.all(np.diff(d) <= 1e-12)                       # decreasing in kappa
    assert np.isclose(d_mode(1e-6, 1.0), 2e-6, rtol=1e-3)         # ~ 2 lam / kappa for lam << kappa
    assert np.isclose(d_mode(1.0, 1e-9), 1.0, atol=1e-6)         # learnt for kappa << lam


def test_path_discrepancy_is_largest_at_horizon():
    s, sig = model_from_fit(LAM, 0.5, 0.1)
    k0 = kappa0_of(LAM, 30)
    s_a, sg_a, rho = reassign_tail(LAM, s, sig, 0.05, k0)
    kap = np.logspace(np.log10(k0), 2, 60)
    diff = N_of(LAM, s_a, sg_a, kap) - N_of(LAM, s, sig, kap)
    assert np.all(np.diff(diff) <= 1e-12) and np.all(diff >= -1e-15)
    # the greedy budget is spent exactly at the horizon
    assert np.isclose(diff[0], 0.05 * N_of(LAM, s, sig, k0)[0], rtol=1e-6)


def test_pair_at_distance_and_gap():
    s, sig = model_from_fit(LAM, 0.5, 0.1)
    n0 = 30
    pr = pair_at_distance(LAM, s, sig, n0, n0 - 1, 0.06, D_target=1.0)
    assert 0.9 < pr["D"] <= 1.0 + 1e-6 or pr["share_reassigned"] >= 0.999
    g8 = forecast_gap(LAM, s, sig, pr["s_alt"], pr["sigma2_alt"], pr["dbar"], 8 * n0)
    g32 = forecast_gap(LAM, s, sig, pr["s_alt"], pr["sigma2_alt"], pr["dbar"], 32 * n0)
    assert g32 > 0 and g32 >= g8 - 1e-9                           # ambiguity grows with the horizon
    assert two_point_bound(g8, tv_gauss(pr["D"])) <= 0.5 * g8


def test_tv_gauss_values():
    assert np.isclose(tv_gauss(0.0), 0.0)
    assert np.isclose(tv_gauss(2.0), 2 * 0.8413447 - 1, atol=1e-6)


def test_kl_matches_monte_carlo_and_zero():
    rng = np.random.default_rng(1)
    n0, K = 12, 40
    lam = np.arange(1, K + 1, dtype=float) ** -1.2
    Z = rng.normal(size=(n0, K)) * np.sqrt(lam)[None, :]
    s, sig = model_from_fit(lam, 0.6, 0.2)
    assert abs(kl_gaussian_data(Z, lam, s, sig, s, sig)) < 1e-9
    s_a, sg_a, _ = reassign_tail(lam, s, sig, 0.2, kappa0_of(lam, n0))
    kl = kl_gaussian_data(Z, lam, s, sig, s_a, sg_a)
    assert kl >= 0
    # Monte-Carlo estimate of E_0[log p0 - log p1] on the centred subspace
    C = np.linalg.qr(np.hstack([np.ones((n0, 1)), np.eye(n0)[:, : n0 - 1]]))[0][:, 1:]
    cov = lambda a, b: C.T @ (((Z * (a / lam)[None, :]) @ Z.T) + b * np.eye(n0)) @ C
    S0, S1 = cov(s, sig), cov(s_a, sg_a)
    Y = rng.multivariate_normal(np.zeros(n0 - 1), S0, size=200000)
    mc = np.mean(multivariate_normal(np.zeros(n0 - 1), S0).logpdf(Y) - multivariate_normal(np.zeros(n0 - 1), S1).logpdf(Y))
    assert abs(mc - kl) < 0.02 + 0.03 * kl
    assert 0 <= tv_from_kl(kl) <= 1


def test_expected_paths_identical_implies_identical_models():
    """Finite spectrum, noiseless path on an interval: the map s -> N(kappa) is injective, i.e. the non-identifiability is a
    stability statement (condition number), not an algebraic one."""
    s, sig = model_from_fit(LAM, 0.5, 0.1)
    kap = np.logspace(-5, 1, 200)
    A = np.hstack([((kap[:, None] / (LAM[None, :] + kap[:, None])) ** 2), np.ones((len(kap), 1))])
    sv = np.linalg.svd(A, compute_uv=False)
    assert sv[-1] > 0                                             # full column rank
    assert sv[0] / sv[-1] > 1e3                                   # but extremely ill-conditioned
