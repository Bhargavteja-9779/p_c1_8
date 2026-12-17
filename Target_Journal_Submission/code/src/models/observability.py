"""Quantitative observability of the gain (revision of Propositions 1 and 2).

Notation as in theory.py. For a model (s, sigma2) and an effective regularisation kappa,
    N(kappa) = sigma2 + sum_k s_k (kappa/(lam_k+kappa))^2 .
Re-assigning a fraction rho_k in [0,1] of the target power of mode k to irreducible noise gives the model
    s'_k = (1 - rho_k) s_k ,  sigma'^2 = sigma^2 + sum_k rho_k s_k ,
and *exactly*
    N'(kappa) - N(kappa) = sum_k rho_k s_k d_k(kappa),   d_k(kappa) = lam_k (lam_k + 2 kappa) / (lam_k + kappa)^2 in (0, 1),
where d_k decreases from 1 (kappa << lam_k: mode fully learnt) to 0 (kappa >> lam_k) and d_k ~ 2 lam_k / kappa for
lam_k << kappa. d_k is the graded detectability of mode k at effective regularisation kappa: the fraction of the mode's power
that changes the bias function if it were noise. No threshold is involved.

Consequences used in the manuscript:
  * path discrepancy: sup_{kappa >= kappa0} (N' - N) = sum_k rho_k s_k d_k(kappa0) (d_k decreasing in kappa);
  * hidden gain: the same re-assignment changes the risk at a larger calibration (kappa_n < kappa0) by
    P(n, kappa_n) sum_k rho_k s_k d_k(kappa_n) >= sum_k rho_k s_k d_k(kappa_n), and d_k(kappa_n)/d_k(kappa0) -> kappa0/kappa_n
    for lam_k << kappa_n: the ratio between what the larger calibration learns and what the pilot sees grows without bound for
    weak modes, so for any positive path tolerance a positive hidden gain exists;
  * for a tolerance eps -> 0 the hidden gain -> 0 (exactly identical expected paths on an interval identify a finite-spectrum
    model: the non-identifiability is a stability, not an algebraic, statement).

The functions below compute, for the B-RPM likelihood (log CV-MSE path, kappa-quadrature weights scaled to m_eff effective
observations, level V profiled out, variance s2 per effective observation), the Mahalanobis distance D between the expected
paths of two models and the log-RMSEP difference of their forecasts at a horizon n. Two-point (Le Cam) bound: any forecaster
that observes data from P1 or P2 has max_j E_j |l_hat - l_j| >= (delta / 2) (1 - TV(P1, P2)); for Gaussian paths with equal
covariance TV = 2 Phi(D/2) - 1.
"""
from __future__ import annotations

import numpy as np
from scipy.linalg import cholesky, solve_triangular
from scipy.stats import norm

from .theory import solve_kappa, df2_of, DEFAULT_MU_REL
from .forecasters import _kappa_quadrature


def d_mode(lam, kappa):
    lam = np.asarray(lam, float)
    return lam * (lam + 2.0 * kappa) / (lam + kappa) ** 2


def model_from_fit(lam, r, eta):
    """B-RPM parametrisation with V = 1: s_k = (1-eta) w_k / sum w, sigma2 = eta, w_k = (lam_k/lam_1)^r."""
    w = (lam / lam.max()) ** r
    return (1.0 - eta) * w / w.sum(), float(eta)


def N_of(lam, s, sigma2, kappa):
    kappa = np.atleast_1d(kappa)
    return sigma2 + ((kappa[:, None] / (lam[None, :] + kappa[:, None])) ** 2) @ s


def kappa0_of(lam, n0):
    return float(solve_kappa(lam, float(n0), np.array([1e-14 * lam.max()]))[0])


def opt_log_rel_risk(lam, s, sigma2, n, mu_rel=DEFAULT_MU_REL):
    """log of min_mu P(n,kappa) N(kappa) (V = 1)."""
    mus = mu_rel * lam.max()
    k = solve_kappa(lam, float(n), mus)
    d2 = df2_of(lam, k)
    with np.errstate(divide="ignore", invalid="ignore"):
        pref = (1.0 + 1.0 / n) / (1.0 - d2 / n)
    pref[d2 >= n] = np.inf
    return float(np.log(np.min(pref * N_of(lam, s, sigma2, k))))


def path_distance(lam, s, sigma2, s2_, sigma2_, n_eff, s2, m_eff=2.0, mu_rel=DEFAULT_MU_REL, cutoff=0.8):
    """Mahalanobis distance D (B-RPM likelihood, V profiled) between the expected log CV paths of two models and the
    profiled level shift dbar (= weighted mean of the log-N differences); returns (D, dbar)."""
    mus = mu_rel * lam.max()
    k = solve_kappa(lam, n_eff, mus)
    d2 = df2_of(lam, k)
    ok = d2 / n_eff <= cutoff
    if ok.sum() < 3:
        ok = d2 / n_eff <= 0.95
    k = k[ok]
    w = _kappa_quadrature(k); w = w / w.sum() * m_eff
    delta = np.log(N_of(lam, s2_, sigma2_, k)) - np.log(N_of(lam, s, sigma2, k))
    dbar = float(np.sum(w * delta) / w.sum())
    D = float(np.sqrt(np.sum(w * (delta - dbar) ** 2) / s2))
    return D, dbar


def reassign_tail(lam, s, sigma2, beta_rel, kappa0):
    """Greedy (weakest modes first) re-assignment of target power to noise until the path discrepancy sum rho s d(kappa0)
    equals beta_rel * N(kappa0). Weakest-first is optimal for the linearised hidden gain because the ratio d(kappa_n)/d(kappa0)
    increases as lam decreases. Returns (s', sigma2', rho)."""
    N0 = float(N_of(lam, s, sigma2, kappa0)[0])
    budget = beta_rel * N0
    c = s * d_mode(lam, kappa0)
    rho = np.zeros(len(lam))
    for k in range(len(lam) - 1, -1, -1):
        if c[k] <= 0:
            rho[k] = 1.0; continue
        if budget >= c[k]:
            rho[k] = 1.0; budget -= c[k]
        else:
            rho[k] = budget / c[k]; budget = 0.0; break
    return (1 - rho) * s, float(sigma2 + np.sum(rho * s)), rho


def pair_at_distance(lam, s, sigma2, n0, n_eff, s2, D_target=1.0, m_eff=2.0):
    """Alternative model (weak-mode power re-assigned to noise, level re-profiled) whose expected path lies at Mahalanobis
    distance D_target from the true model's. Returns dict(s_alt, sigma2_alt, rho, D, dbar, beta, share_reassigned)."""
    k0 = kappa0_of(lam, n_eff)
    f = lambda b: path_distance(lam, s, sigma2, *reassign_tail(lam, s, sigma2, b, k0)[:2], n_eff, s2, m_eff)[0]
    hi = 1.0
    if f(hi) < D_target:                                       # even the full re-assignment stays within the tolerance
        b = hi
    else:
        lo = 1e-8
        for _ in range(60):
            mid = np.sqrt(lo * hi)
            if f(mid) < D_target:
                lo = mid
            else:
                hi = mid
        b = lo
    s_a, sig_a, rho = reassign_tail(lam, s, sigma2, b, k0)
    D, dbar = path_distance(lam, s, sigma2, s_a, sig_a, n_eff, s2, m_eff)
    return dict(s_alt=s_a, sigma2_alt=sig_a, rho=rho, D=D, dbar=dbar, beta=b, share_reassigned=float(np.sum(rho * s) / np.sum(s)))


def forecast_gap(lam, s, sigma2, s_a, sig_a, dbar, n):
    """Difference of the two models' forecasts of log RMSEP(n) after the level of the alternative has been re-profiled
    (V' = V exp(-dbar)): 0.5 * (log rho'_min(n) - log rho_min(n) - dbar)."""
    return 0.5 * (opt_log_rel_risk(lam, s_a, sig_a, n) - opt_log_rel_risk(lam, s, sigma2, n) - dbar)


def tv_gauss(D):
    return float(2.0 * norm.cdf(D / 2.0) - 1.0)


def two_point_bound(delta, tv):
    """Le Cam: max_j E_j |l_hat - l_j| >= (|delta| / 2)(1 - TV)."""
    return 0.5 * abs(delta) * (1.0 - tv)


def kl_gaussian_data(Z, lam, s, sigma2, s_a, sig_a, scale_alt=1.0):
    """KL(P_true || P_alt) in nats between the distributions of the CENTRED pilot reference values y | X under the
    Gaussian-coefficient model with E gamma_k^2 = s_k / lam_k (mode scores Z = (X - mean) U, n0 x K):
        Cov(y | X) = sum_k (s_k / lam_k) z_k z_k' + sigma2 I   (intercept removed by centring)."""
    n0 = Z.shape[0]
    C = np.linalg.qr(np.hstack([np.ones((n0, 1)), np.eye(n0)[:, : n0 - 1]]))[0][:, 1:]     # n0 x (n0-1) basis orthogonal to 1
    def cov(sv, sg):
        return (Z * (sv / lam)[None, :]) @ Z.T + sg * np.eye(n0)
    S0 = C.T @ cov(s, sigma2) @ C
    S1 = C.T @ cov(s_a * scale_alt, sig_a * scale_alt) @ C
    m = n0 - 1
    L0 = cholesky(S0, lower=True); L1 = cholesky(S1, lower=True)
    A = solve_triangular(L1, L0, lower=True)
    tr = float(np.sum(A ** 2))
    return 0.5 * (tr - m + 2.0 * (np.sum(np.log(np.diag(L1))) - np.sum(np.log(np.diag(L0)))))


def tv_from_kl(kl):
    kl = max(kl, 0.0)
    return float(min(np.sqrt(kl / 2.0), np.sqrt(1.0 - np.exp(-kl)), 1.0))
