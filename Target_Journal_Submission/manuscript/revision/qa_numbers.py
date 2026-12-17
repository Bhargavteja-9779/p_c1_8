#!/usr/bin/env python3
"""QA: every new number quoted in the revised manuscript is recomputed from tables/TR*.csv and must appear in the text."""
import os
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
TAB = os.path.join(ROOT, "tables")
txt = open(os.path.join(HERE, "manuscript_revised_clean.md")).read()
bad = []


def need(label, s):
    if s not in txt:
        bad.append((label, s))


def f3(x):
    return f"{x:.3f}"


def f2(x):
    return f"{x:.2f}"


def pct(x, nd=0):
    return f"{100 * x:.{nd}f}%"


# --- TR1 observability
d = pd.read_csv(os.path.join(TAB, "TR1_observability_pairs.csv"))
d1 = d[(d.D_target == 1.0) & (d.ratio == 8)]
g = d1.groupby("n0")
need("TR1 bound D1 25", f3(g.bound_path.median()[25])); need("TR1 bound 50", f3(g.bound_path.median()[50]))
need("TR1 bound 100", f3(g.bound_path.median()[100])); need("TR1 bound 200", f3(g.bound_path.median()[200]))
need("TR1 delta 25", f2(g.delta_gain.median()[25])); need("TR1 reassigned 25", pct(g.share_signal_reassigned.median()[25]))
need("TR1 hidden 25", pct(g.hidden_share.median()[25]))
for n, nd in ((25, 1), (50, 1), (100, 1), (200, 1)):
    need(f"KL gauss {n}", f"{g.kl_data_gauss.median()[n]:.{nd}f}"); need(f"KL real {n}", f"{g.kl_data_real.median()[n]:.{nd}f}")
ratio = g.kl_data_gauss.median() / 0.5
need("KL ratio min", f"{ratio.min():.1f}"); need("KL ratio max", f"{ratio.max():.1f}")
best = d.loc[d.groupby(["task", "n0", "ratio"]).bound_path.idxmax()]; b8 = best[best.ratio == 8].groupby("n0").bound_path.median()
for n in (25, 50, 100, 200):
    need(f"best-D bound {n}", f3(b8[n]))
# --- TR2 B-RPM-ML
t2 = pd.read_csv(os.path.join(TAB, "TR2_brpm_ml.csv")).set_index("quantity")
need("ML level", f3(t2.loc["level MAE", "B-RPM-ML"])); need("ML gain", f3(t2.loc["gain MAE", "B-RPM-ML"]))
need("B-RPM level subset", f3(t2.loc["level MAE", "B-RPM"])); need("FLAT level subset", f3(t2.loc["level MAE", "FLAT"]))
need("B-RPM gain subset", f3(t2.loc["gain MAE", "B-RPM"]))
p2 = pd.read_csv(os.path.join(TAB, "TR2b_brpm_ml_paired.csv"))
r = p2[(p2.endpoint == "lvl") & (p2.reference == "brpm")].iloc[0]
need("ML-B level diff", f"{r.mean_improvement_of_ML:.3f}".replace("-", "−")); need("ML-B level ci", f"{r.ci_lo:.3f}".replace("-", "−"))
r = p2[(p2.endpoint == "gain") & (p2.reference == "brpm")].iloc[0]
need("ML-B gain diff", f"{r.mean_improvement_of_ML:.3f}".replace("-", "−")); need("ML-B gain p", f"p = {r.p:.2f}")
# --- TR3 LV
lv = pd.read_csv(os.path.join(TAB, "TR3_pls_latent_variables.csv"))
c30 = lv[lv.cap == 30].groupby("n").agg(m=("lv_mean", "mean"), s=("share_at_cap", "mean"))
for n in (25, 50, 100, 200):
    need(f"LV mean {n}", f"{c30.m[n]:.1f}")
for n in (400, 800, 1600, 3200, 6400):
    need(f"cap share {n}", pct(c30.s[n]))
for cap in (10, 15, 20):
    v = lv[(lv.cap == cap) & (lv.n == 6400)].log_rmse_ratio_vs_cap30.median(); need(f"cap{cap} 6400", f"+{v:.3f}")
mx = max(abs(lv[(lv.cap < 30) & (lv.n <= 400) & (lv.n == n)].log_rmse_ratio_vs_cap30.median()) for n in (25, 50, 100, 200, 400) for _ in [0])
assert mx <= 0.03 + 1e-9, mx
# --- TR3b PLS
t3 = pd.read_csv(os.path.join(TAB, "TR3b_pls_forecast.csv")).set_index("method")
for m in ("FLAT", "B-RPM", "RPM", "SLOPE-T", "IPL3", "WEI"):
    need(f"PLS level {m}", f3(t3.loc[m, "level_mae_anchored"]))
need("PLS gain B-RPM", f3(t3.loc["B-RPM", "gain_mae"])); need("PLS gain FLAT", f3(t3.loc["FLAT", "gain_mae"])); need("PLS gain SLOPE", f3(t3.loc["SLOPE-T", "gain_mae"]))
# --- TR4 sequential
t4 = pd.read_csv(os.path.join(TAB, "TR4_sequential_summary_n0_50.csv")).set_index(["policy", "class"])
gq = "G B-RPM-guided (q=0.8)"
need("G success", pct(t4.loc[(gq, "attainable"), "success"])); need("D1 success", pct(t4.loc[("D1 doubling", "attainable"), "success"]))
need("G unatt", f"{100 * t4.loc[(gq, 'unattainable'), 'cost_rel_budget']:.1f}%")
need("D1 unatt", pct(t4.loc[("D1 doubling", "unattainable"), "cost_rel_budget"])); need("D3 unatt", pct(t4.loc[("D3 doubling + plateau stop", "unattainable"), "cost_rel_budget"]))
need("G cost/oracle", f2(t4.loc[(gq, "attainable"), "cost_rel_oracle"])); need("D1 cost/oracle", f2(t4.loc[("D1 doubling", "attainable"), "cost_rel_oracle"]))
for k in (25, 100):
    t = pd.read_csv(os.path.join(TAB, f"TR4_sequential_summary_n0_{k}.csv")).set_index(["policy", "class"])
    need(f"G success n0={k}", pct(t.loc[(gq, "attainable"), "success"])); need(f"D1 success n0={k}", pct(t.loc[("D1 doubling", "attainable"), "success"]))
    need(f"G unatt n0={k}", f"{100 * t.loc[(gq, 'unattainable'), 'cost_rel_budget']:.1f}%")
# --- TR5 misspec
t5 = pd.read_csv(os.path.join(TAB, "TR5_misspec_summary.csv")).set_index(["scenario", "method"])
for sc in ("ref", "scatter", "band", "both"):
    need(f"misspec level {sc}", f3(t5.loc[(sc, "B-RPM"), "level_mae"])); need(f"misspec gain {sc}", f3(t5.loc[(sc, "B-RPM"), "gain_mae"]))
need("FLAT scatter level", f3(t5.loc[("scatter", "FLAT"), "level_mae"])); need("FLAT scatter gain", f3(t5.loc[("scatter", "FLAT"), "gain_mae"]))
need("anti level", f3(t5.loc[("anti", "B-RPM"), "level_mae"])); need("tail level", f3(t5.loc[("tail", "B-RPM"), "level_mae"]))
need("anti gain", f3(t5.loc[("anti", "B-RPM"), "gain_mae"])); need("tail gain", f3(t5.loc[("tail", "B-RPM"), "gain_mae"]))
need("cov anti/tail", f"{100*t5.loc[('anti', 'B-RPM'), 'cov80']:.0f}–{100*t5.loc[('tail', 'B-RPM'), 'cov80']:.0f}%")
# --- TR6 conditions
t6 = pd.read_csv(os.path.join(TAB, "TR6_conditions.csv"))
x = t6[(t6.stratum_type == "extrapolation ratio") & (t6.endpoint == "Level error") & (t6.stratum == "2x")].iloc[0]
need("2x FLAT level", f3(x["FLAT"])); need("2x B-RPM level", f3(x["B-RPM"]))
for n in (25, 50, 100, 200):
    r = t6[(t6.stratum_type == "pilot size") & (t6.stratum == f"n0={n}")]
    need(f"gain B-RPM n0={n}", f3(r[r.endpoint == "Gain error"]["B-RPM"].iloc[0])); need(f"gain FLAT n0={n}", f3(r[r.endpoint == "Gain error"]["FLAT"].iloc[0]))
    need(f"lvl FLAT n0={n}", f3(r[r.endpoint == "Level error"]["FLAT"].iloc[0])); need(f"lvl B-RPM n0={n}", f3(r[r.endpoint == "Level error"]["B-RPM"].iloc[0]))
print("checked; mismatches:", len(bad))
for b in bad:
    print("  MISSING", b)
sys.exit(1 if bad else 0)
