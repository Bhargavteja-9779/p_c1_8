#!/usr/bin/env python3
"""Revised Supplementary Material = the SUBMITTED supplement (user's polished version, unchanged) + new items.

New items (inserted after Table S30, before Figure S1; Note 5 appended):
  Tables S31-S38 (a/b parts) from tables/TR*.csv, Supplementary Note 5 (pre-specification of the sequential study).
Also: title line updated, intro sentence extended, captions of S2/S3 flagged as superseded.
Output: out/Supplementary_Material_clean.docx/.pdf and out/Supplementary_Material_changes_highlighted.docx/.pdf
"""
import copy
import os
import subprocess
import sys

import numpy as np
import pandas as pd
import docx
from docx.oxml import parse_xml
from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
TAB = os.path.join(ROOT, "tables")
BASE = os.path.join(HERE, "base", "08_Supplementary_Material_submitted.docx")
OUT = os.path.join(HERE, "out")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = f'xmlns:w="{W}"'
NEW_TITLE = ("What can a pilot set tell about a calibration learning curve? An observability limit of the "
             "cross-validation path for sample-size planning in spectroscopy")


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


HL = False  # highlight new material (set per build)


def run(text, bold=False, italic=False):
    rpr = ""
    if bold or italic or HL:
        rpr = "<w:rPr>" + ("<w:b/><w:bCs/>" if bold else "") + ("<w:i/><w:iCs/>" if italic else "") + \
              ('<w:highlight w:val="yellow"/>' if HL else "") + "</w:rPr>"
    return f'<w:r>{rpr}<w:t xml:space="preserve">{esc(text)}</w:t></w:r>'


def para(style, runs, keep_next=False):
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/>' + ("<w:keepNext/>" if keep_next else "") + "</w:pPr>"
    return parse_xml(f"<w:p {NS}>{ppr}{''.join(runs)}</w:p>")


def caption(label, text):
    return para("TableCaption", [run(label, bold=True), run(" " + text)], keep_next=True)


def spacer():
    return parse_xml(f"<w:p {NS}><w:pPr><w:pStyle w:val=\"Normal\"/></w:pPr></w:p>")


def table(header, rows, widths):
    assert abs(sum(widths) - 9072) <= 40, sum(widths)
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)

    def cell(txt, w, bold=False, top=False, bottom=None):
        b = ""
        if top or bottom:
            b = "<w:tcBorders>" + (f'<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>' if top else "") + \
                (f'<w:bottom w:val="single" w:sz="{bottom}" w:space="0" w:color="000000"/>' if bottom else "") + "</w:tcBorders>"
        return (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{b}</w:tcPr><w:p><w:pPr><w:pStyle w:val="TableText"/></w:pPr>'
                f'{run(txt, bold=bold) if bold else run(txt)}</w:p></w:tc>')
    # header cells must not be highlighted
    global HL
    save, HL = HL, False  # tables are never highlighted; only captions, text and Note 5
    out = ['<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>' +
           "".join(cell(h, w, bold=True, top=True, bottom=4) for h, w in zip(header, widths)) + "</w:tr>"]
    for i, r in enumerate(rows):
        last = i == len(rows) - 1
        out.append("<w:tr><w:trPr><w:cantSplit/></w:trPr>" +
                   "".join(cell(c, w, bottom=8 if last else None) for c, w in zip(r, widths)) + "</w:tr>")
    xml_hl = save
    xml = (f'<w:tbl {NS}><w:tblPr><w:tblStyle w:val="Table"/><w:tblW w:w="{sum(widths)}" w:type="dxa"/><w:tblLayout w:type="fixed"/>'
           '<w:tblCellMar><w:left w:w="57" w:type="dxa"/><w:right w:w="57" w:type="dxa"/></w:tblCellMar>'
           '<w:tblLook w:val="0020" w:firstRow="1" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="0" w:noVBand="0"/></w:tblPr>'
           f'<w:tblGrid>{grid}</w:tblGrid>{"".join(out)}</w:tbl>')
    HL = xml_hl
    return parse_xml(xml)


def f(x, nd=3):
    return "–" if pd.isna(x) else f"{x:.{nd}f}".replace("-", "−")


def pv(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def ci(lo, hi):
    return f"[{f(lo)}, {f(hi)}]"


# --------------------------------------------------------------------------------------------- tables
def t_s31():
    d = pd.read_csv(os.path.join(TAB, "TR1_observability_pairs.csv"))
    d1 = d[(d.D_target == 1.0) & (d.ratio == 8)]
    g = d1.groupby("n0")
    ns = [25, 50, 100, 200]
    best = d.loc[d.groupby(["task", "n0", "ratio"]).bound_path.idxmax()]
    b8 = best[best.ratio == 8].groupby("n0").bound_path.median()
    rows = [
        ["Tasks with a pilot of this size"] + [str(g.task.nunique()[n]) for n in ns],
        ["Share of the apparent error floor N(κ₀) that is learnable target power (%)"] + [f(100 * g.hidden_share.median()[n], 1) for n in ns],
        ["Target power that the pilot's path attributes to noise (% of total target power)"] + [f(100 * g.signal_seen_as_noise.median()[n], 1) for n in ns],
        ["Share of target power that can be re-assigned to noise within D = 1 (%)"] + [f(100 * g.share_signal_reassigned.median()[n], 1) for n in ns],
        ["Resulting change of the forecast log-RMSEP at 8 times the pilot size"] + [f(g.delta_gain.median()[n]) for n in ns],
        ["Two-point lower bound on the worst-case log error (Proposition 2), D = 1"] + [f(g.bound_path.median()[n]) for n in ns],
        ["Same, best distance D of the grid"] + [f(b8[n]) for n in ns],
        ["Information separating the pair in the path: D²/2 (nats)"] + ["0.5"] * 4,
        ["Information separating the pair in the labelled data, Gaussian designs: KL (nats)"] + [f(g.kl_data_gauss.median()[n], 2) for n in ns],
        ["Same, real pilots: KL (nats)"] + [f(g.kl_data_real.median()[n], 2) for n in ns],
        ["Ratio of the Gaussian-design KL to the path information"] + [f(g.kl_data_gauss.median()[n] / 0.5, 1) for n in ns],
    ]
    return [(caption("Table S31.", "Observability numerics of Section 4.3 and Fig. 5 (task-level medians). Pairs of models whose expected cross-validation paths "
                     "differ by one standard deviation of the path's sampling noise (D = 1) while the learning curve at 8 times the pilot size differs; "
                     "hidden-signal shares are from the large-sample fits. Tasks whose spectra have fewer than n₀ + 3 eigenvalues "
                     "(spectral variables after sub-sampling) are omitted for that pilot size, so fewer tasks enter at 100 and 200 samples. Data: tables/TR1_observability_pairs.csv."),
             table(["Quantity", "n₀ = 25", "n₀ = 50", "n₀ = 100", "n₀ = 200"], rows, [4672, 1100, 1100, 1100, 1100]))]


def t_s32():
    lv = pd.read_csv(os.path.join(TAB, "TR3_pls_latent_variables.csv"))
    ns = sorted(lv.n.unique())
    c30 = lv[lv.cap == 30].groupby("n").agg(m=("lv_mean", "mean"), s=("share_at_cap", "mean"), t=("task", "nunique"))
    rows = []
    for n in ns:
        r = [str(n), str(int(c30.t[n])), f(c30.m[n], 1), f(100 * c30.s[n], 1)]
        for cap in (10, 15, 20):
            v = lv[(lv.cap == cap) & (lv.n == n)].log_rmse_ratio_vs_cap30.median()
            r.append(("+" if v >= 0 else "") + f(v))
        rows.append(r)
    return [(caption("Table S32.", "Number of latent variables selected by cross-validated PLS (cap of 30) and effect of a smaller cap (Section 3.3). Mean over tasks of the mean "
                     "number of selected latent variables, share of fits that selected the cap, and median over tasks of the change in log-RMSE of the PLS "
                     "calibration on the test set when the cap is lowered to 10, 15 or 20 (positive: worse). Pilots of the first split, 30 repetitions per task and size; "
                     "33 tasks (tablet and CGL archives not re-processed). Data: tables/TR3_pls_latent_variables.csv."),
             table(["Calibration size n", "Tasks", "Mean LV (cap 30)", "At cap 30 (%)", "Δ log-RMSE, cap 10", "cap 15", "cap 20"],
                   rows, [1500, 800, 1400, 1300, 1572, 1250, 1250]))]


def t_s33():
    a = pd.read_csv(os.path.join(TAB, "TR3b_pls_forecast.csv"))
    rows = [[r.method, str(int(r.n_tasks)), f(r.level_mae_anchored), f(r.level_mae_direct), f(r.level_median_anchored), f(r.bias_anchored), f(r.gain_mae)]
            for r in a.itertuples()]
    b = pd.read_csv(os.path.join(TAB, "TR3c_pls_paired.csv"))
    nm = {"level": "Level", "gain": "Gain", "level_direct_vs_anchored": "Level: ridge forecast used unchanged vs anchored on the PLS pilot"}
    rows2 = []
    for r in b.itertuples():
        ref = "–" if r.endpoint == "level_direct_vs_anchored" else r.reference
        rows2.append([nm[r.endpoint], r.method, ref, f(r.mean_improvement), ci(r.ci_lo, r.ci_hi), pv(r.p), f"{int(r.wins)}/{int(r.n_tasks)}"])
    return [(caption("Table S33a.", "Forecasts of the PLS learning curve from the pilot (Section 4.5; 33 tasks; first ten pilots of the first split, pilot sizes 25–200, horizons n ≥ 2n₀). "
                     "Level error: mean absolute log error of the forecast RMSEP, with the forecast anchored on the pilot's own PLS cross-validated error (anchored) or the ridge forecast "
                     "used unchanged (direct); bias: mean signed log error (anchored); gain error: absolute error of the forecast change in log-RMSEP between the pilot size and the horizon. "
                     "Data: tables/TR3b_pls_forecast.csv."),
             table(["Forecaster", "Tasks", "Level error (anchored)", "Level error (direct)", "Median level error", "Bias (anchored)", "Gain error"],
                   rows, [1700, 700, 1300, 1250, 1300, 1400, 1422])),
            (caption("Table S33b.", "Paired comparisons for the PLS forecasts (task-level; positive: B-RPM more accurate than the reference; bootstrap 95% CI over tasks; two-sided Wilcoxon p, "
                     "unadjusted; tasks better: number of tasks in which B-RPM was more accurate). Data: tables/TR3c_pls_paired.csv."),
             table(["Endpoint", "Method", "Reference", "Mean improvement", "95% CI", "p", "Tasks better"],
                   rows2, [2800, 900, 1000, 1200, 1500, 800, 872]))]


def t_s34():
    a = pd.read_csv(os.path.join(TAB, "TR2_brpm_ml.csv"))
    rows = [[r["quantity"].replace("level MAE", "Level error").replace("gain MAE", "Gain error"), f(r["B-RPM-ML"]), f(r["B-RPM"]), f(r["FLAT"]), f(r["SLOPE-T"])] for _, r in a.iterrows()]
    b = pd.read_csv(os.path.join(TAB, "TR2b_brpm_ml_paired.csv"))
    en = {"lvl": "Level", "gain": "Gain"}; rn = {"brpm": "B-RPM", "flat": "FLAT", "slope": "SLOPE-T"}
    rows2 = [[en[r.endpoint], rn[r.reference], f(r.mean_improvement_of_ML), ci(r.ci_lo, r.ci_hi), pv(r.p), f"{int(r.wins)}/{int(r.n_tasks)}"] for r in b.itertuples()]
    return [(caption("Table S34a.", "B-RPM-ML (path likelihood replaced by the marginal likelihood of the pilot's reference values) against B-RPM and the baselines on the same pilots "
                     "(Section 4.3; 33 tasks; ten pilots per task and pilot size; ridge ground truth). Level: mean absolute log error of the RMSEP; gain: mean absolute error of the "
                     "change in log-RMSEP. Data: tables/TR2_brpm_ml.csv."),
             table(["Endpoint", "B-RPM-ML", "B-RPM", "FLAT", "SLOPE-T"], rows, [2672, 1600, 1600, 1600, 1600])),
            (caption("Table S34b.", "Paired comparisons of B-RPM-ML with the references (positive: B-RPM-ML more accurate; bootstrap 95% CI over tasks; Wilcoxon p, unadjusted). "
                     "Data: tables/TR2b_brpm_ml_paired.csv."),
             table(["Endpoint", "Reference", "Mean improvement", "95% CI", "p", "Tasks better"], rows2, [1300, 1500, 1800, 2000, 1100, 1372]))]


def t_s35():
    a = pd.read_csv(os.path.join(TAB, "TR5_misspec_summary.csv"))
    sc = {"ref": "Reference", "scatter": "Scatter", "band": "Band (modes 15–60)", "both": "Scatter + band", "anti": "Anti-aligned (r = −0.5)", "tail": "Tail (modes 60–150) + scatter"}
    mn = {"B-RPM": "B-RPM", "B-RPM-flat": "B-RPM, flat prior", "FLAT": "FLAT"}
    rows = []
    for s in ("ref", "scatter", "band", "both", "anti", "tail"):
        for m in ("B-RPM", "B-RPM-flat", "FLAT"):
            r = a[(a.scenario == s) & (a.method == m)].iloc[0]
            rows.append([sc[s] if m == "B-RPM" else "", mn[m], f(r.level_mae), f(r.level_bias), f(r.gain_mae), f(r.gain_true),
                         "–" if pd.isna(r.cov80) else f(r.cov80, 2), "–" if pd.isna(r.compat_cov) else f(r.compat_cov, 2)])
    return [(caption("Table S35.", "Misspecification study (Section 4.11; simulation, 30 pilots of 30, 60 and 120 samples for each of two noise fractions, Monte-Carlo ground truth). "
                     "Scenarios: Reference (alignment exponents r ∈ {0.5, 1, 2}); Scatter (the three leading modes carry 30 times the variance and no signal); Band (signal confined to modes 15–60); "
                     "Scatter + band; Anti-aligned (target power rises towards the weakest modes, r = −0.5); Tail (signal in modes 60–150 with scatter). B-RPM: real-data prior; B-RPM, flat prior: "
                     "uninformative prior on r and the noise fraction; FLAT: no-improvement rule. Level and gain: mean absolute log error and mean absolute error of the change in "
                     "log-RMSEP; true gain: mean true change in log-RMSEP; 80% band: coverage of the 80% posterior band; compatible set: coverage of the prior-free compatible set. "
                     "Data: tables/TR5_misspec_summary.csv."),
             table(["Scenario", "Method", "Level error", "Level bias", "Gain error", "True gain", "80% band", "Compatible set"],
                   rows, [1900, 1450, 900, 900, 900, 900, 900, 1222]))]


POL = {"BUY N_max": "BUY: buy the whole budget at once", "D1 doubling": "D1: double the set, stop at CV ≤ target",
       "D2 doubling, 10% margin": "D2: double, stop at CV ≤ 0.9 × target", "D3 doubling + plateau stop": "D3: double, stop if CV improved < 5% (futility)",
       "S1 sqrt(2) growth": "S1: grow by √2, stop at CV ≤ target", "G B-RPM-guided (q=0.8)": "G: B-RPM-guided (q = 0.8, q_f = 0.10; primary)",
       "G B-RPM-guided (q=0.5)": "G with q = 0.5", "G B-RPM-guided (q=0.9)": "G with q = 0.9", "G B-RPM-guided (q_f=0.05)": "G with q_f = 0.05",
       "G B-RPM-guided (q_f=0.20)": "G with q_f = 0.20", "G B-RPM-guided, same-source prior": "G with prior from the same data sources",
       "G B-RPM one-shot jump (no cap)": "G without limit on the step size"}
ORDER = ["BUY N_max", "D1 doubling", "D2 doubling, 10% margin", "D3 doubling + plateau stop", "S1 sqrt(2) growth", "G B-RPM-guided (q=0.8)",
         "G B-RPM-guided (q=0.5)", "G B-RPM-guided (q=0.9)", "G B-RPM-guided (q_f=0.05)", "G B-RPM-guided (q_f=0.20)",
         "G B-RPM-guided, same-source prior", "G B-RPM one-shot jump (no cap)"]


def t_s36():
    t = pd.read_csv(os.path.join(TAB, "TR4_sequential_summary_n0_50.csv")).set_index(["policy", "class"])
    comp = pd.read_csv(os.path.join(TAB, "TR4c_sequential_composition.csv")).set_index("cls")
    rows = []
    for p in ORDER[:6]:
        a, b, u = t.loc[(p, "attainable")], t.loc[(p, "borderline")], t.loc[(p, "unattainable")]
        rows.append([POL[p], f(a.success), f"{a.success_lo:.2f}–{a.success_hi:.2f}".replace("-", "–"), f(a.cost_rel_oracle, 2), f(100 * a.cost_rel_budget, 1),
                     f(b.success), f(100 * u.cost_rel_budget, 1)])
    tt = pd.read_csv(os.path.join(TAB, "TR4b_sequential_tests.csv"))
    nm = {"success": "Success probability", "cost_rel_budget": "Budget spent (share of N_max)", "false_stop": "False stop", "declared": "Success declared"}
    cn = {"D1 doubling": "D1", "D2 doubling, 10% margin": "D2", "D3 doubling + plateau stop": "D3", "S1 sqrt(2) growth": "S1", "BUY N_max": "BUY"}
    rows2 = [[cn[r.b], r._3.capitalize(), nm[r.metric], f(r.mean_diff), ci(r.ci_lo, r.ci_hi), pv(r.p), f"{int(r.a_better_or_equal)}/{int(r.n_tasks)}"]
             for r in tt.itertuples()]
    cap = (f"Sequential campaigns, pilot of 50 samples, 24 tasks with a budget of at least 800 samples, 20 nested campaigns per task and five required RPD values per task "
           f"(Section 4.9; Supplementary Note 5). Cells (task × RPD) were classified before the policies were run as attainable ({int(comp.cells['attainable'])} cells, {int(comp.tasks['attainable'])} tasks), "
           f"unattainable ({int(comp.cells['unattainable'])} cells, {int(comp.tasks['unattainable'])} tasks) or borderline ({int(comp.cells['borderline'])} cells, {int(comp.tasks['borderline'])} tasks). "
           "Success: success declared by the policy and test RMSEP of the final calibration ≤ target. Cost ÷ oracle: reference analyses bought relative to the smallest sufficient size "
           "(attainable cells). Budget spent: share of the budget N_max used. Averages over cells and campaigns; 95% intervals of the success probability (bootstrap over tasks) in the "
           "third column. Data: tables/TR4_sequential_summary_n0_50.csv.")
    return [(caption("Table S36a.", cap),
             table(["Policy", "Attainable: success", "95% interval", "Attainable: cost ÷ oracle", "Attainable: budget spent (%)", "Borderline: success", "Unattainable: budget spent (%)"],
                   rows, [2872, 950, 1000, 1000, 1100, 1050, 1100])),
            (caption("Table S36b.", "Paired comparisons of the B-RPM-guided policy (G, q = 0.8) with the simple strategies (task level; difference G minus comparator; bootstrap 95% CI over tasks; "
                     "Wilcoxon p, unadjusted; tasks G ≥ comparator: tasks in which G was at least as good, i.e. for success, at least as high, for budget and false stops, at most as high). "
                     "Data: tables/TR4b_sequential_tests.csv."),
             table(["Comparator", "Class", "Metric", "G − comparator", "95% CI", "p", "Tasks"], rows2, [1100, 1250, 2250, 1100, 1700, 800, 872]))]


def t_s37():
    ts = {n: pd.read_csv(os.path.join(TAB, f"TR4_sequential_summary_n0_{n}.csv")).set_index(["policy", "class"]) for n in (25, 50, 100)}
    rows = []
    for p in ORDER:
        r = [POL[p]]
        for n in (25, 50, 100):
            r += [f(ts[n].loc[(p, "attainable"), "success"]), f(100 * ts[n].loc[(p, "unattainable"), "cost_rel_budget"], 1)]
        rows.append(r)
    return [(caption("Table S37.", "Sensitivity of the sequential campaign study to the pilot size (25, 50, 100 samples) and to the planner's parameters (rows below the primary configuration). "
                     "Success probability on attainable cells and share of the budget spent on unattainable cells; q: probability required for the size to buy; q_f: futility threshold. "
                     "Pilots of 25 and 100 samples were pre-specified as sensitivity analyses; the planner variants were specified in the analysis script before the outcomes were computed. "
                     "Data: tables/TR4_sequential_summary_n0_{25,50,100}.csv."),
             table(["Policy", "n₀ = 25: success", "n₀ = 25: budget (%)", "n₀ = 50: success", "n₀ = 50: budget (%)", "n₀ = 100: success", "n₀ = 100: budget (%)"],
                   rows, [2772, 1050, 1050, 1050, 1050, 1050, 1050]))]


def t_s38():
    a = pd.read_csv(os.path.join(TAB, "TR6_conditions.csv"))
    meth = ["B-RPM", "B-RPM-LOFO", "FLAT", "SLOPE-T", "SLOPE-T-LOFO", "RPM", "IPL3"]
    order_r = ["2x", "4x", "8x", "16x or more", "n0=25", "n0=50", "n0=100", "n0=200"]
    rows = []
    for ep in ("Level error", "Gain error"):
        for s in order_r:
            r = a[(a.stratum == s) & (a.endpoint == ep)].iloc[0]
            rows.append([("Ratio " + s.replace("16x or more", "≥16×").replace("x", "×")) if "x" in s else s.replace("n0=", "n₀ = "), ep.replace(" error", "")] + [f(r[m]) for m in meth])
    b = pd.read_csv(os.path.join(TAB, "TR6b_conditions_paired.csv"))
    rows2 = [[("Ratio " + r.stratum.replace("16x or more", "≥16×").replace("x", "×")) if r.stratum != "all" else "All", r.endpoint, r.method, r.reference, f(r.mean_improvement),
              ci(r.ci_lo, r.ci_hi), pv(r.p), f"{int(r.wins)}/{int(r.n_tasks)}"] for r in b.itertuples()]
    return [(caption("Table S38a.", "Where each forecaster is accurate (Section 4.6): level error (mean absolute log error of the RMSEP) and gain error by extrapolation ratio (calibration size to be forecast "
                     "divided by the pilot size) and by pilot size (ratio ≥16×: 16 times the pilot size or more); task-level means over pilots, 38 tasks. Data: tables/TR6_conditions.csv."),
             table(["Stratum", "Endpoint"] + meth, rows, [1900, 850, 850, 1150, 750, 900, 1150, 750, 772])),
            (caption("Table S38b.", "Paired comparisons of B-RPM and B-RPM-LOFO with the no-improvement rule (FLAT) and the transferred slope (SLOPE-T; SLOPE-T-LOFO for B-RPM-LOFO) by extrapolation ratio "
                     "(task-level; positive: the first method is more accurate; bootstrap 95% CI over tasks; Wilcoxon p, unadjusted; tasks better: number of tasks in which the first method was more accurate). "
                     "Data: tables/TR6b_conditions_paired.csv."),
             table(["Stratum", "Endpoint", "Method", "Reference", "Mean improvement", "95% CI", "p", "Tasks better"],
                   rows2, [1100, 800, 1150, 1250, 1250, 1700, 850, 972]))]


# --------------------------------------------------------------------------------------------- Note 5
def note5():
    P = lambda t, style="BodyText": para(style, [run(t)])
    out = [para("Heading1", [run("Supplementary Note 5: Pre-specification of the sequential campaign study (revision)")])]
    out.append(para("FirstParagraph", [run("Status and dating. ", bold=True),
        run("The sequential campaign study of Section 4.9 was designed after the reviews of the first version of the manuscript had been received (15–16 December 2026). Its targets, "
            "classification of cells, policies and parameters were written in the header of the analysis script (code/experiments/sequential_analysis.py) and recorded in the project's "
            "version-control history on 17 December 2026 (commit b75ba81), together with the code that generates the nested campaigns and with the first-stage tables "
            "(cross-validated RMSEP, test RMSEP and B-RPM forecasts of every nested set), and before the policy outcomes were computed. The script and the header were not changed "
            "afterwards (the second commit, eadb4f2, adds the outcomes). The dating rests on the version-control history, which the authors control; "
            "the commit identifiers allow it to be verified once the repository is shared. The other additions of the revision (observability numerics, PLS forecasts, "
            "B-RPM-ML, misspecification simulations, analysis by extrapolation ratio) are exploratory and were not pre-specified.")]))
    out.append(para("Heading2", [run("Fixed specification")]))
    items = [
        ("Campaigns. ", "For each of the 24 tasks with a largest calibration size N_max of at least 800 samples (soils of the open soil spectral library and mango fruit), 20 campaigns were simulated. "
         "A campaign draws a random ordering of the calibration pool; the calibration set after the k-th purchase is the first n samples of this ordering (nested sets), on a √2 grid "
         "(25, 35, 50, 71, 100, … up to N_max). The analyst sees only the leave-one-group-out cross-validated RMSEP of the current set and, for the guided policy, the B-RPM forecast computed from it."),
        ("Targets. ", "Required RPD = SD(y)/RMSEP ∈ {1.5, 2, 2.5, 3, 4}, with SD(y) the standard deviation of the references in the pool. Targets are therefore independent of the data "
         "and some cannot be reached."),
        ("Classes. ", "A cell (task, RPD) is attainable if the expected ridge RMSEP at N_max corresponds to an RPD of at least 1.10 times the target, unattainable if it is at most the target divided "
         "by 1.10, and borderline otherwise (reported separately). The classes use the stored ground-truth learning curves of the first design; they are never available to the policies."),
        ("Pilot. ", "n₀ = 50 (primary); n₀ = 25 and 100 as sensitivity analyses."),
        ("Stopping and success. ", "A campaign stops with success declared as soon as the cross-validated RMSEP of the current set is at or below the target; it stops with the target declared "
         "unattainable when the budget N_max is exhausted or when a policy-specific futility rule fires. Success = success declared and realised test RMSEP of the final calibration "
         "(group-disjoint test set) at or below the target."),
        ("Policies. ", "D1: double the set at each stage, stop at CV ≤ target. D2: as D1 with a 10% safety margin (stop at CV ≤ 0.9 × target). D3: as D1 and declare the target unattainable "
         "if the CV error improved by less than 5% over the last doubling. S1: grow by √2 per stage. BUY: buy N_max at once. G (B-RPM-guided): at each stage compute from the forecast the "
         "probability P(RMSEP(m) ≤ target) for all larger sizes m (posterior-predictive; spread recalibrated on other data sources and families); stop if CV ≤ target; declare the target "
         "unattainable if P at N_max is below q_f; otherwise move to the smallest m with P ≥ q (doubling if none), but to at most four times the current size. Primary parameters: q = 0.8, "
         "q_f = 0.10; B-RPM prior from other families (leave-one-family-out), so that the prior of a task never contains its own family. Variants (q = 0.5, 0.9; q_f = 0.05, 0.20; prior "
         "from the same data sources; no limit on the step size) are reported in Table S37."),
        ("Oracle. ", "The smallest grid size whose expected RMSEP meets the target (no further analyses for unattainable targets)."),
        ("Endpoints and analysis. ", "Success probability and the share of the budget spent on attainable cells; the share of the budget spent on unattainable cells; cost relative to the oracle "
         "(attainable cells); success on borderline cells (reported separately). All quantities are averaged over the 20 campaigns and over cells within a task; the task is the unit "
         "of resampling (bootstrap 95% intervals; paired Wilcoxon signed-rank tests of G against each simple strategy, unadjusted)."),
    ]
    for h, t in items:
        out.append(para("BodyText", [run(h, bold=True), run(t)]))
    out.append(para("Heading2", [run("Limits of the pre-specification")]))
    out.append(P("The recalibration factors that widen the posterior bands of B-RPM for the guided policy were estimated from the stored forecasts of the first design on other data sources and "
                 "families, which were evaluated before this study; they therefore do not contain information on the campaigns simulated here but they are not independent of the benchmark. "
                 "The 24 tasks are those with a sufficiently large pool; targets and classes depend on the stored ground-truth curves of these tasks. The result that the guided policy "
                 "did not raise the success probability above that of simple doubling is reported as obtained and was not changed by any later analysis choice."))
    return out


# --------------------------------------------------------------------------------------------- main
def build(highlight, outname):
    global HL
    HL = highlight
    d = docx.Document(BASE)
    body = d.element.body
    ch = list(body.iterchildren())
    # locate anchors
    s30_tbl = None
    for i, c in enumerate(ch):
        if c.tag.endswith("}p") and "".join(c.itertext()).startswith("Table S30."):
            s30_tbl = ch[i + 1]
            assert s30_tbl.tag.endswith("}tbl")
    # title and intro
    p_title = ch[1]
    for t in p_title.iter(f"{{{W}}}t"):
        if t.text.startswith("What can a pilot"):
            t.text = NEW_TITLE
    p_intro = ch[2]
    intro_t = next(p_intro.iter(f"{{{W}}}t"))
    assert intro_t.text.startswith("All tables and figures below")
    p_intro.append(parse_xml(f"<w:r {NS}>" + ('<w:rPr><w:highlight w:val="yellow"/></w:rPr>' if HL else "") +
                             '<w:t xml:space="preserve"> Tables S31–S38 and Supplementary Note 5 were added in the revision; '
                             'Tables S2–S3 (campaign-planning case study of the first version, with independent pilots and attainable targets) are retained for transparency and '
                             'are superseded by the sequential campaign study of Section 4.9 (Tables S36–S37).</w:t></w:r>'))
    # captions of S2/S3: flag as superseded
    for c in ch:
        if c.tag.endswith("}p"):
            txt = "".join(c.itertext())
            if txt.startswith("Table S2.") or txt.startswith("Table S3."):
                c.append(parse_xml(f"<w:r {NS}>" + ('<w:rPr><w:highlight w:val="yellow"/></w:rPr>' if HL else "") +
                                   '<w:t xml:space="preserve"> First version of the planning study; superseded by Tables S36–S37.</w:t></w:r>'))
    # new tables after S30
    new = []
    for fn in (t_s31, t_s32, t_s33, t_s34, t_s35, t_s36, t_s37, t_s38):
        for cap, tbl in fn():
            new += [cap, tbl, spacer()]
    anchor = s30_tbl
    for el in new:
        anchor.addnext(el)
        anchor = el
    # Note 5 at the end (before final sectPr)
    sect = body.find(f"{{{W}}}sectPr")
    for el in note5():
        sect.addprevious(el)
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, outname + ".docx")
    d.save(out)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", OUT, out], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("built", out)


if __name__ == "__main__":
    build(False, "Supplementary_Material_clean")
    build(True, "Supplementary_Material_changes_highlighted")
