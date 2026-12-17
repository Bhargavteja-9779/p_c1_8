"""Analysis of B-RPM-ML against B-RPM and FLAT on the identical pilots (first 10 pilots of split 0, 33 tasks with accessible raw data).
Output: tables/TR2_brpm_ml.csv, tables/TR2b_brpm_ml_paired.csv."""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from experiments.bayes_analysis import load_all, add_slope, add_gain, paired


def run(paths):
    ml = pd.read_csv(os.path.join(paths["results"], "brpm_ml_forecasts.csv"))
    df = add_gain(add_slope(load_all(paths["raw_out"]), paths["raw_out"])[0])
    key = ["task", "split", "n0", "pilot", "n"]
    b = df[df.method == "B-RPM"][key + ["fc_logrmse", "truth_ridge_logrmse", "pilot_cv_logrmse", "truth_n0", "gain_post_sd", "gain_true"]]
    f = df[df.method == "FLAT"][key + ["fc_logrmse"]].rename(columns={"fc_logrmse": "fc_flat"})
    s = df[df.method == "SLOPE-T"][key + ["fc_logrmse"]].rename(columns={"fc_logrmse": "fc_slope"})
    d = ml.merge(b, on=key).merge(f, on=key).merge(s, on=key)
    d = d[d.n / d.n0 >= 2]
    for nm, col in (("ml", "fc_ml"), ("brpm", "fc_logrmse"), ("flat", "fc_flat"), ("slope", "fc_slope")):
        d[f"lvl_{nm}"] = (d[col] - d.truth_ridge_logrmse).abs()
        d[f"gain_{nm}"] = ((d[col] - d.pilot_cv_logrmse) - d.gain_true).abs()
    tm = d.groupby("task").agg(**{c: (c, "mean") for c in d.columns if c.startswith(("lvl_", "gain_")) and c != "gain_true"},
                               gsd_ml=("gain_sd_ml", "mean"), gsd_brpm=("gain_post_sd", "mean"))
    T = pd.DataFrame({"quantity": ["level MAE", "gain MAE"],
                      "B-RPM-ML": [tm.lvl_ml.mean(), tm.gain_ml.mean()], "B-RPM": [tm.lvl_brpm.mean(), tm.gain_brpm.mean()],
                      "FLAT": [tm.lvl_flat.mean(), tm.gain_flat.mean()], "SLOPE-T": [tm.lvl_slope.mean(), tm.gain_slope.mean()]})
    T.to_csv(os.path.join(paths["tables"], "TR2_brpm_ml.csv"), index=False)
    rows = []
    for ep in ("lvl", "gain"):
        for ref in ("brpm", "flat", "slope"):
            r = paired(tm[f"{ep}_ml"].values, tm[f"{ep}_{ref}"].values)   # positive = B-RPM-ML better than reference
            rows.append({"endpoint": ep, "reference": ref, "mean_improvement_of_ML": r["mean_diff"], "ci_lo": r["lo"], "ci_hi": r["hi"], "p": r["p"],
                         "wins": r["wins"], "n_tasks": r["n"]})
    P = pd.DataFrame(rows); P.to_csv(os.path.join(paths["tables"], "TR2b_brpm_ml_paired.csv"), index=False)
    g = tm[["gsd_ml", "gsd_brpm"]].mean()
    print(T.round(3).to_string()); print(P.round(4).to_string())
    print("mean gain posterior sd: B-RPM-ML %.3f   B-RPM %.3f" % (g.gsd_ml, g.gsd_brpm))
    return T, P, g


if __name__ == "__main__":
    HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); root = os.path.abspath(os.path.join(HERE, ".."))
    run({"raw_out": os.path.join(root, "results", "raw"), "results": os.path.join(root, "results"), "tables": os.path.join(root, "tables")})
