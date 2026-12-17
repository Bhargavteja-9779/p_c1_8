"""Policies for a genuinely sequential, nested calibration campaign (revision, reviewer 2). Uses the tables of sequential.py.

PRE-SPECIFIED BEFORE ANY OUTCOME WAS COMPUTED (parameters fixed in this header, committed with the code):
  targets      required RPD = SD(y)/RMSEP in {1.5, 2, 2.5, 3, 4} (independent of the data; SD(y) = SD of the pool references);
  classes      cell (task, RPD) is ATTAINABLE if the expected ridge RMSEP at the budget N_max satisfies RPD(N_max) >= 1.10 x RPD_target,
               UNATTAINABLE if RPD(N_max) <= RPD_target / 1.10, otherwise BORDERLINE (reported separately);
  pilot        n0 = 50 (primary); 25 and 100 as sensitivity;
  stopping     a campaign STOPS with 'success declared' as soon as the cross-validated RMSEP of the current set is <= target; it stops with
               'target declared unattainable' when the budget N_max is exhausted (or a policy-specific futility rule fires);
  success      success = success declared AND the realised test RMSEP of the final calibration <= target;
  policies     D1  doubling (n -> 2n), stop at CV <= T                      [simple sequential strategy 1]
               D2  doubling, stop at CV <= 0.9 T (10 % safety margin)       [simple sequential strategy 2]
               D3  doubling, additionally stop (unattainable) if CV improved by < 5 % over the last doubling   [simple strategy 3]
               S1  growth by sqrt(2) per stage, stop at CV <= T            [smaller batches]
               BUY buy N_max at once
               G   B-RPM-guided: at each stage forecast P(RMSEP(m) <= T) for all larger sizes m (posterior-predictive, spread recalibrated
                   on other sources / families); stop if CV <= T; declare unattainable if P(N_max) < q_f; otherwise go to the smallest m with
                   P >= q (or double if none), but at most 4x the current size. q = 0.8, q_f = 0.10 (primary), prior from OTHER FAMILIES (LOFO);
  oracle       smallest grid size whose expected RMSEP meets the target (0 additional analyses for unattainable targets).
Everything is averaged over the 20 nested campaigns per task; the task is the unit of resampling.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm, wilcoxon

RPDS = (1.5, 2.0, 2.5, 3.0, 4.0)
MARGIN = np.log(1.10)
Q, QF, CAP = 0.8, 0.10, 4


def load_tables(seq_dir):
    out = {}
    for f in sorted(os.listdir(seq_dir)):
        if f.startswith("seq_") and f.endswith(".npz"):
            z = np.load(os.path.join(seq_dir, f), allow_pickle=True)
            out[f[4:-4].replace("__", ":")] = {k: z[k] for k in z.files}
    return out


def calibration_factors(raw_dir, cache):
    """Spread-inflation factors of the B-RPM predictive distribution estimated on OTHER sources (LOSO) / families (LOFO)."""
    if os.path.exists(cache):
        j = json.load(open(cache)); return {k: v for k, v in j.items()}
    from experiments.bayes_analysis import load_all, add_slope
    from experiments.campaign import _recal
    df = load_all(raw_dir); df, _ = add_slope(df, raw_dir)
    cfac, _ = _recal(df)
    j = {(k if isinstance(k, str) else f"{k[0]}|{k[1]}"): float(v) for k, v in cfac.items()}
    json.dump(j, open(cache, "w"), indent=1)
    return j


# ---------------------------------------------------------------------------------------------------------------- policies
def pol_doubling(cv, logT, i0, iB, step=2, margin=0.0, plateau=None):
    i = i0; prev = None
    while True:
        if cv[i] <= logT + margin:
            return i, True
        if i >= iB:
            return i, False
        if plateau is not None and prev is not None and cv[i] - cv[prev] > np.log(1 - plateau):
            return i, False
        prev = i; i = min(i + step, iB)


def pol_guided(cv, fc, sd, cfac, logT, i0, iB, q=Q, qf=QF, cap=CAP):
    i = i0
    while True:
        if cv[i] <= logT:
            return i, True
        if i >= iB:
            return i, False
        j = np.arange(i + 1, iB + 1)
        P = norm.cdf((logT - fc[i, j]) / np.maximum(sd[i, j] * cfac, 1e-3))
        if P[-1] < qf:
            return i, False
        ok = np.flatnonzero(P >= q)
        tgt = j[ok[0]] if len(ok) else i + 2
        i = int(min(tgt, i + cap, iB))


def pol_buy(cv, logT, iB):
    return iB, bool(cv[iB] <= logT)


def simulate(tables, cfac_d, n0s=(50,), policies=None):
    rows = []
    for task, z in tables.items():
        grid = z["grid"]; G = len(grid); iB = G - 1
        sdy = float(z["sd_y"]); et = z["exp_truth"]
        src, fam = str(z["source"]), str(z["family"])
        cf_lofo = cfac_d.get(f"LOFO|{fam}", cfac_d.get(src, 1.0))
        cf_loso = cfac_d.get(src, 1.0)
        for rpd in RPDS:
            logT = np.log(sdy / rpd)
            rpd_B = sdy / np.exp(et[-1])
            cls = "attainable" if np.log(rpd_B / rpd) >= MARGIN else ("unattainable" if np.log(rpd_B / rpd) <= -MARGIN else "borderline")
            ok_oracle = np.flatnonzero(et <= logT)
            n_star = int(grid[ok_oracle[0]]) if len(ok_oracle) else np.nan
            for n0 in n0s:
                i0 = int(np.flatnonzero(grid == n0)[0])
                for c in range(z["cv"].shape[0]):
                    cv, te = z["cv"][c], z["te"][c]
                    plist = {
                        "D1 doubling": lambda: pol_doubling(cv, logT, i0, iB),
                        "D2 doubling, 10% margin": lambda: pol_doubling(cv, logT, i0, iB, margin=np.log(0.9)),
                        "D3 doubling + plateau stop": lambda: pol_doubling(cv, logT, i0, iB, plateau=0.05),
                        "S1 sqrt(2) growth": lambda: pol_doubling(cv, logT, i0, iB, step=1),
                        "BUY N_max": lambda: pol_buy(cv, logT, iB),
                        "G B-RPM-guided (q=0.8)": lambda: pol_guided(cv, z["fc_lofo"][c], z["sd_lofo"][c], cf_lofo, logT, i0, iB),
                        "G B-RPM-guided (q=0.5)": lambda: pol_guided(cv, z["fc_lofo"][c], z["sd_lofo"][c], cf_lofo, logT, i0, iB, q=0.5),
                        "G B-RPM-guided (q=0.9)": lambda: pol_guided(cv, z["fc_lofo"][c], z["sd_lofo"][c], cf_lofo, logT, i0, iB, q=0.9),
                        "G B-RPM-guided (q_f=0.05)": lambda: pol_guided(cv, z["fc_lofo"][c], z["sd_lofo"][c], cf_lofo, logT, i0, iB, qf=0.05),
                        "G B-RPM-guided (q_f=0.20)": lambda: pol_guided(cv, z["fc_lofo"][c], z["sd_lofo"][c], cf_lofo, logT, i0, iB, qf=0.20),
                        "G B-RPM-guided, same-source prior": lambda: pol_guided(cv, z["fc_loso"][c], z["sd_loso"][c], cf_loso, logT, i0, iB),
                        "G B-RPM one-shot jump (no cap)": lambda: pol_guided(cv, z["fc_lofo"][c], z["sd_lofo"][c], cf_lofo, logT, i0, iB, cap=99),
                    }
                    if policies:
                        plist = {k: v for k, v in plist.items() if k in policies}
                    for nm, fn in plist.items():
                        i, decl = fn()
                        rows.append({"task": task, "family": fam, "source": src, "rpd": rpd, "cls": cls, "n0": n0, "campaign": c,
                                     "policy": nm, "cost": int(grid[i]), "n_budget": int(grid[iB]), "n_star": n_star,
                                     "declared_success": bool(decl), "true_ok": bool(te[i] <= logT),
                                     "success": bool(decl and te[i] <= logT), "pilot_enough": bool(i == i0 and decl)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------------------------------- summaries
def cell_table(R):
    """Average over campaigns -> one row per (policy, task, rpd, n0)."""
    g = R.groupby(["policy", "task", "family", "rpd", "cls", "n0"], as_index=False)
    c = g.agg(cost=("cost", "mean"), n_budget=("n_budget", "first"), n_star=("n_star", "first"), declared=("declared_success", "mean"),
              true_ok=("true_ok", "mean"), success=("success", "mean"))
    c["cost_rel_budget"] = c.cost / c.n_budget
    c["cost_rel_oracle"] = c.cost / c.n_star
    c["false_stop"] = c.declared - c.success          # success declared but realised RMSEP above target
    return c


def summarise(C, n0=50, boots=2000, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for (pol, cls), d in C[C.n0 == n0].groupby(["policy", "cls"]):
        tasks = d.task.unique()
        # task-level means over the task's cells in this class
        t = d.groupby("task")[["success", "declared", "false_stop", "cost_rel_budget", "cost_rel_oracle"]].mean()
        est = t.mean()
        bs = np.array([t.loc[rng.choice(tasks, len(tasks))].mean().values for _ in range(boots)])
        ci = np.quantile(bs, [0.025, 0.975], axis=0)
        rec = {"policy": pol, "class": cls, "n_tasks": len(tasks), "n_cells": len(d)}
        for k, col in enumerate(t.columns):
            rec[col] = float(est[col]); rec[col + "_lo"] = float(ci[0, k]); rec[col + "_hi"] = float(ci[1, k])
        rows.append(rec)
    return pd.DataFrame(rows)


def paired_vs(C, a, b, cls, col, n0=50):
    A = C[(C.policy == a) & (C.cls == cls) & (C.n0 == n0)].groupby("task")[col].mean()
    B = C[(C.policy == b) & (C.cls == cls) & (C.n0 == n0)].groupby("task")[col].mean()
    d = (A - B).dropna()
    try:
        p = float(wilcoxon(d).pvalue)
    except ValueError:
        p = 1.0
    rng = np.random.default_rng(1); bs = [rng.choice(d.values, len(d)).mean() for _ in range(4000)]
    return {"a": a, "b": b, "class": cls, "metric": col, "mean_diff": float(d.mean()), "ci_lo": float(np.quantile(bs, 0.025)),
            "ci_hi": float(np.quantile(bs, 0.975)), "p": p, "n_tasks": len(d), "a_better_or_equal": int((d <= 0).sum()) if col.startswith("cost") else int((d >= 0).sum())}


def run(paths):
    seq_dir = os.path.join(paths["results"], "sequential")
    tables = load_tables(seq_dir)
    cfac = calibration_factors(paths["raw_out"], os.path.join(seq_dir, "cfac.json"))
    R = simulate(tables, cfac, n0s=(25, 50, 100))
    R.to_csv(os.path.join(seq_dir, "policy_outcomes.csv.gz"), index=False)
    C = cell_table(R)
    out = {}
    for n0 in (25, 50, 100):
        S = summarise(C, n0)
        S.to_csv(os.path.join(paths["tables"], f"TR4_sequential_summary_n0_{n0}.csv"), index=False)
        out[n0] = S
    tests = []
    for cls in ("attainable", "unattainable"):
        for b in ("D1 doubling", "D2 doubling, 10% margin", "D3 doubling + plateau stop", "S1 sqrt(2) growth", "BUY N_max"):
            for col in (("success", "cost_rel_budget", "false_stop") if cls == "attainable" else ("cost_rel_budget", "declared")):
                tests.append(paired_vs(C, "G B-RPM-guided (q=0.8)", b, cls, col))
    pd.DataFrame(tests).to_csv(os.path.join(paths["tables"], "TR4b_sequential_tests.csv"), index=False)
    # class composition
    comp = C[(C.policy == "D1 doubling") & (C.n0 == 50)].groupby("cls").agg(cells=("task", "size"), tasks=("task", "nunique"))
    comp.to_csv(os.path.join(paths["tables"], "TR4c_sequential_composition.csv"))
    return R, C, out, comp


if __name__ == "__main__":
    HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    root = os.path.abspath(os.path.join(HERE, ".."))
    paths = {"raw_out": os.path.join(root, "results", "raw"), "results": os.path.join(root, "results"), "tables": os.path.join(root, "tables")}
    R, C, out, comp = run(paths)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    print(comp)
    for cls in ("attainable", "unattainable", "borderline"):
        s = out[50][out[50]["class"] == cls]
        print("\n==", cls)
        print(s[["policy", "n_tasks", "n_cells", "success", "declared", "false_stop", "cost_rel_budget", "cost_rel_oracle"]].round(3).to_string(index=False))
