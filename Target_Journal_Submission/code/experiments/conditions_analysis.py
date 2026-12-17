"""Where does B-RPM pay off? (revision, reviewer 2). Task-level mean level and gain errors of the key forecasters by extrapolation
ratio and by pilot size, with paired comparisons of B-RPM-LOFO (cross-family prior) against FLAT and the transferred slope.
Output: tables/TR6_conditions.csv, tables/TR6b_conditions_paired.csv."""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from experiments.bayes_analysis import load_all, add_slope, add_gain, paired

METHODS = ["B-RPM", "B-RPM-LOFO", "FLAT", "SLOPE-T", "SLOPE-T-LOFO", "RPM", "IPL3"]


def run(paths):
    raw = paths["raw_out"]
    df = add_gain(add_slope(load_all(raw), raw)[0])
    ev = df[(df.ratio >= 2) & df.method.isin(METHODS)].copy()
    ev["stratum_ratio"] = pd.cut(ev.ratio, [1, 2.5, 5, 10, 1000], labels=["2x", "4x", "8x", "16x or more"])
    ev["stratum_n0"] = ev.n0.map(lambda v: f"n0={int(v)}")
    rows = []
    for name, col in (("extrapolation ratio", "stratum_ratio"), ("pilot size", "stratum_n0")):
        for lev, ep, epn in (("level", "abs_err", "Level error"), ("gain", "gain_abs_err", "Gain error")):
            g = ev.groupby(["task", col, "method"], observed=True)[ep].mean().groupby([col, "method"], observed=True).mean().unstack()
            for s in g.index:
                rows.append({"stratum_type": name, "stratum": str(s), "endpoint": epn, **{m: float(g.loc[s, m]) for m in METHODS}})
    T = pd.DataFrame(rows); T.to_csv(os.path.join(paths["tables"], "TR6_conditions.csv"), index=False)
    out = []
    for name, col in (("extrapolation ratio", "stratum_ratio"), ("all", None)):
        groups = [(s, ev[ev[col] == s]) for s in ev[col].cat.categories] if col else [("all", ev)]
        for s, e in groups:
            for ep, epn in (("abs_err", "Level"), ("gain_abs_err", "Gain")):
                tm = e.groupby(["task", "method"])[ep].mean().unstack()
                for ref, m in (("FLAT", "B-RPM"), ("SLOPE-T", "B-RPM"), ("FLAT", "B-RPM-LOFO"), ("SLOPE-T-LOFO", "B-RPM-LOFO")):
                    r = paired(tm[m].values, tm[ref].values)          # positive = m better than ref
                    out.append({"stratum": str(s), "endpoint": epn, "method": m, "reference": ref, "mean_improvement": r["mean_diff"],
                                "ci_lo": r["lo"], "ci_hi": r["hi"], "p": r["p"], "wins": r["wins"], "n_tasks": r["n"]})
    P = pd.DataFrame(out); P.to_csv(os.path.join(paths["tables"], "TR6b_conditions_paired.csv"), index=False)
    pd.set_option("display.width", 250)
    print(T.round(3).to_string()); print(P.round(4).to_string())


if __name__ == "__main__":
    HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); root = os.path.abspath(os.path.join(HERE, ".."))
    run({"raw_out": os.path.join(root, "results", "raw"), "tables": os.path.join(root, "tables")})
