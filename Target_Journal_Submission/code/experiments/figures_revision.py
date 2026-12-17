"""Figures added in the revision (generated from tables/TR*.csv; no typed numbers)."""
from __future__ import annotations

import os

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from experiments.figures import _save, INK, INK2, MUTED
from src.models.observability import d_mode

BLUE, ORANGE, AQUA, YEL, GREY = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#8a8984"


def fig_graded(paths):
    """Fig. 5: graded observability. (a) detectability weight, (b) share of target signal that is hidden / exchangeable with noise,
    (c) path-level lower bound vs achieved level error, (d) information in the CV path vs the full pilot data (KL, nats)."""
    d = pd.read_csv(os.path.join(paths["tables"], "TR1_observability_pairs.csv"))
    d = d[(d.D_target == 1.0) & (d.ratio == 8)]
    n0s = [25, 50, 100, 200]
    fig, axs = plt.subplots(2, 2, figsize=(7.2, 5.6)); axs = axs.ravel()
    ax = axs[0]
    x = np.logspace(-3, 1.5, 300)
    for kr, c, lab in ((1.0, BLUE, r"pilot ($\kappa=\kappa_0$)"), (1 / 4, AQUA, r"$n=4n_0$ ($\kappa\approx\kappa_0/4$)"), (1 / 16, ORANGE, r"$n=16n_0$ ($\kappa\approx\kappa_0/16$)")):
        ax.plot(x, d_mode(x, kr), color=c, label=lab)
    ax.plot(x, np.minimum(2 * x, 1.0), color=MUTED, ls=":", lw=1.0, label=r"$2\lambda/\kappa_0$")
    ax.set_xscale("log"); ax.set_xlabel(r"mode variance $\lambda_k/\kappa_0$"); ax.set_ylabel(r"$d_k(\kappa)$ (share of mode power seen as noise)")
    ax.set_title("(a) Graded detectability of a spectral mode"); ax.legend(loc="upper left", fontsize=6.0)
    ax.set_ylim(0, 1.05)
    def box(ax, col, color, title, ylabel, pct=False, lab=None):
        data = [d[d.n0 == n][col].dropna().values for n in n0s]
        data = [v * (100 if pct else 1) for v in data]
        bp = ax.boxplot(data, positions=range(len(n0s)), widths=0.55, patch_artist=True, showfliers=False, medianprops=dict(color=INK, lw=1.4))
        for p in bp["boxes"]:
            p.set_facecolor(color); p.set_alpha(0.35); p.set_edgecolor(MUTED)
        ax.set_xticks(range(len(n0s))); ax.set_xticklabels([str(n) for n in n0s]); ax.set_xlabel("pilot size $n_0$")
        ax.set_title(title); ax.set_ylabel(ylabel)
    box(axs[1], "hidden_share", BLUE, "(b) Learnable signal inside the error floor", "share of the error floor at $\\kappa_0$ (%)", pct=True)
    box(axs[2], "bound_path", ORANGE, "(c) Lower bound for path-based forecasts", "log error (bound) and achieved level error")
    # reference: achieved level error of FLAT / B-RPM by pilot size
    cond = pd.read_csv(os.path.join(paths["tables"], "TR6_conditions.csv"))
    c = cond[(cond.stratum_type == "pilot size") & (cond.endpoint == "Level error")].set_index("stratum")
    for m, col, mk in (("FLAT", AQUA, "^"), ("B-RPM", BLUE, "o")):
        axs[2].plot(range(4), [c.loc[f"n0={n}", m] for n in n0s], color=col, marker=mk, ls="none", label=f"achieved: {m}")
    axs[2].legend(loc="upper right", fontsize=6.0)
    ax = axs[3]
    kp = d.groupby("n0").apply(lambda g: np.median(0.5 * g.D ** 2)).reindex(n0s)
    kg = d.groupby("n0").kl_data_gauss.median().reindex(n0s)
    kr = d.groupby("n0").kl_data_real.median().reindex(n0s)
    xs = np.arange(4)
    ax.bar(xs - 0.27, kp.values, 0.27, color=ORANGE, alpha=0.8, label="CV path")
    ax.bar(xs, kg.values, 0.27, color=BLUE, alpha=0.8, label="pilot data (Gaussian design)")
    ax.bar(xs + 0.27, kr.values, 0.27, color=AQUA, alpha=0.8, label="pilot data (real spectra)")
    ax.set_xticks(xs); ax.set_xticklabels([str(n) for n in n0s]); ax.set_xlabel("pilot size $n_0$"); ax.set_ylabel("information separating the pair (nats)")
    ax.set_title("(d) Information in the CV path vs the pilot data"); ax.legend(loc="upper left", fontsize=6.0)
    fig.tight_layout(); _save(fig, paths, "Fig5_graded_observability")


POLICIES = [("BUY N_max", "Buy all"), ("D1 doubling", "Doubling"), ("D2 doubling, 10% margin", "Doubling, 10% margin"),
            ("D3 doubling + plateau stop", "Doubling + plateau stop"), ("S1 sqrt(2) growth", r"$\sqrt{2}$ growth"), ("G B-RPM-guided (q=0.8)", "B-RPM-guided")]


def fig_sequential(paths):
    t = pd.read_csv(os.path.join(paths["tables"], "TR4_sequential_summary_n0_50.csv"))
    fig, axs = plt.subplots(1, 3, figsize=(7.6, 3.1))
    spec = [("attainable", "success", "(a) Attainable targets:\nprobability of reaching the target", None),
            ("attainable", "cost_rel_oracle", "(b) Attainable targets:\nreference analyses relative to the oracle", None),
            ("unattainable", "cost_rel_budget", "(c) Unattainable targets:\nshare of the budget spent", None)]
    for ax, (cls, col, title, _) in zip(axs, spec):
        s = t[t["class"] == cls].set_index("policy")
        for i, (p, lab) in enumerate(POLICIES):
            if p not in s.index:
                continue
            v, lo, hi = s.loc[p, col], s.loc[p, col + "_lo"], s.loc[p, col + "_hi"]
            if not np.isfinite(v):
                continue
            isg = p.startswith("G ")
            if col == "cost_rel_oracle":
                ax.errorbar(i, v, yerr=[[v - lo], [hi - v]], color=BLUE if isg else INK2, marker="o", ms=5, capsize=2, lw=1.0)
            else:
                ax.bar(i, v, color=BLUE if isg else GREY, alpha=0.9 if isg else 0.55, width=0.7)
                ax.errorbar(i, v, yerr=[[v - lo], [hi - v]], color=INK, capsize=2, lw=1.0)
        ax.set_xticks(range(len(POLICIES))); ax.set_xticklabels([l for _, l in POLICIES], fontsize=6.2, rotation=35, ha="right", rotation_mode="anchor")
        ax.set_title(title, fontsize=7.4)
    axs[0].set_ylim(0, 1.05); axs[2].set_ylim(0, 1.05)
    axs[1].set_ylabel("ratio"); axs[1].set_yscale("log"); axs[1].set_ylim(0.8, 3.0); axs[1].annotate("43× (off scale)", (0, 2.8), ha="left", fontsize=6.5); axs[1].set_yticks([1, 2, 3]); axs[1].set_yticklabels(["1", "2", "3"]); axs[1].yaxis.set_minor_formatter(plt.NullFormatter()); axs[0].set_ylabel("probability"); axs[2].set_ylabel("share of budget")
    axs[1].axhline(1, color=MUTED, lw=0.8, ls=":")
    fig.tight_layout(); _save(fig, paths, "Fig9_sequential_campaigns")


if __name__ == "__main__":
    HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); root = os.path.abspath(os.path.join(HERE, ".."))
    paths = {"tables": os.path.join(root, "tables"), "figures": os.path.join(root, "figures"), "results": os.path.join(root, "results")}
    fig_graded(paths); fig_sequential(paths)
