#!/usr/bin/env python3
"""Assemble the revised manuscript (Markdown) from the submitted-version text (manuscript/build/manuscript_full.md) and the revision blocks.

Output: manuscript_revised_marked.md (new/changed text between ⟦ ⟧) and manuscript_revised_clean.md.
Tables 4-6 are generated from tables/TR*.csv so that every number in them is machine-generated.
"""
import json
import os
import re
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "manuscript", "build"))
import edits_intro as EI  # noqa: E402
import edits_methods as EM  # noqa: E402
from build_manuscript import table_md  # noqa: E402

TAB = os.path.join(ROOT, "tables")
FIG = os.path.join(ROOT, "figures")


def read(p):
    return open(os.path.join(HERE, "blocks", p)).read().rstrip("\n")


def sub1(md, old, new, what=""):
    n = md.count(old)
    if n != 1:
        raise ValueError(f"anchor found {n} times ({what}): {old[:80]!r}")
    return md.replace(old, new)


def section(md, start, end):
    i = md.index(start); j = md.index(end, i + 1)
    return i, j


def replace_between(md, start, end, new):
    i, j = section(md, start, end)
    return md[:i] + new.rstrip("\n") + "\n\n" + md[j:]


def replace_paragraph(md, startswith, new):
    i = md.index(startswith)
    assert md.count(startswith) == 1, startswith
    j = md.index("\n\n", i)
    return md[:i] + new + md[j:]


def insert_before(md, anchor, new):
    assert md.count(anchor) == 1, anchor
    i = md.index(anchor)
    return md[:i] + new.rstrip("\n") + "\n\n" + md[i:]


def insert_after_paragraph(md, startswith, new):
    i = md.index(startswith); assert md.count(startswith) == 1, startswith
    j = md.index("\n\n", i)
    return md[:j] + "\n\n" + new.rstrip("\n") + md[j:]


# ---------------------------------------------------------------------------------------------------------------- renumbering of the base text
def renumber_base(md):
    fig = {"5": "6", "6": "7", "7": "8"}
    tab = {"2": "3", "3": "7"}
    sec = {"5": "7", "6": "8", "7": "9", "8": "10", "9": "11", "10": "12"}
    md = re.sub(r"Fig\. (\d+)", lambda m: "Fig. " + fig.get(m.group(1), m.group(1)), md)
    md = re.sub(r"(?<![A-Za-z])Table (\d+)\b", lambda m: "Table " + tab.get(m.group(1), m.group(1)), md)
    md = re.sub(r"(Sections? )4\.(\d+)\b", lambda m: m.group(1) + "4." + sec.get(m.group(2), m.group(2)), md)
    md = re.sub(r"(?m)^## 4\.(\d+)\.", lambda m: "## 4." + sec.get(m.group(1), m.group(1)) + ".", md)
    return md


# ---------------------------------------------------------------------------------------------------------------- tables
def table4():
    t = pd.read_csv(os.path.join(TAB, "TR6_conditions.csv")); p = pd.read_csv(os.path.join(TAB, "TR6b_conditions_paired.csv"))
    tasks = p[(p.endpoint == "Level") & (p.method == "B-RPM") & (p.reference == "FLAT")].set_index("stratum").n_tasks
    rows = []
    for s, lab in (("2x", "2×"), ("4x", "4×"), ("8x", "8×"), ("16x or more", "16× or more")):
        for ep in ("Level error", "Gain error"):
            r = t[(t.stratum_type == "extrapolation ratio") & (t.stratum == s) & (t.endpoint == ep)].iloc[0]
            rows.append({"Extrapolation $n/n_0$": lab, "Tasks": int(tasks[s]), "Endpoint": ep.replace(" error", ""),
                         "No improvement": r["FLAT"], "Slope (LOSO)": r["SLOPE-T"], "B-RPM (LOSO)": r["B-RPM"],
                         "Slope (LOFO)": r["SLOPE-T-LOFO"], "B-RPM (LOFO)": r["B-RPM-LOFO"]})
    return _tbl(pd.DataFrame(rows))


def _tbl(df, caption="X", label="X"):
    s = table_md(df, caption, label)
    return s.split("\n\n", 1)[1].strip("\n")


def table5():
    t = pd.read_csv(os.path.join(TAB, "TR3b_pls_forecast.csv")).set_index("method")
    names = {"FLAT": "No improvement (pilot PLS CV error)", "B-RPM": "B-RPM (LOSO prior)", "B-RPM-LOFO": "B-RPM (LOFO prior)",
             "RPM": "RPM, r = 1", "IPL3": "Inverse power law (IPL3) [8]", "WEI": "Scaling exponent [25]", "SLOPE-T": "Transferred slope (LOSO)"}
    order = ["B-RPM", "B-RPM-LOFO", "RPM", "IPL3", "WEI", "FLAT", "SLOPE-T"]
    rows = [{"Method": names[m], "Level error": t.loc[m, "level_mae_anchored"], "Level error (direct)": t.loc[m, "level_mae_direct"],
             "Gain error": t.loc[m, "gain_mae"], "Bias": t.loc[m, "bias_anchored"]} for m in order]
    return _tbl(pd.DataFrame(rows))


POL = [("BUY N_max", "Buy $N_{\\max}$ at once"), ("D1 doubling", "Doubling (D1)"), ("D2 doubling, 10% margin", "Doubling, 10% margin (D2)"),
       ("D3 doubling + plateau stop", "Doubling + plateau stop (D3)"), ("S1 sqrt(2) growth", "$\\sqrt{2}$ growth (S1)"),
       ("G B-RPM-guided (q=0.8)", "B-RPM-guided (G)")]


def table6():
    t = pd.read_csv(os.path.join(TAB, "TR4_sequential_summary_n0_50.csv"))
    def ci(r, c, f="{:.2f}"):
        return (f + " [" + f + ", " + f + "]").format(r[c], r[c + "_lo"], r[c + "_hi"])
    rows = []
    for p, lab in POL:
        s = t[t.policy == p].set_index("class")
        a, u, b = s.loc["attainable"], s.loc["unattainable"], s.loc["borderline"]
        rows.append({"Policy": lab, "Attainable: success": ci(a, "success"),
                     "Attainable: analyses vs oracle": (f"{a.cost_rel_oracle:.1f}" if a.cost_rel_oracle > 10 else f"{a.cost_rel_oracle:.2f}") + " [" +
                     f"{a.cost_rel_oracle_lo:.2f}, {a.cost_rel_oracle_hi:.2f}]" if a.cost_rel_oracle < 10 else f"{a.cost_rel_oracle:.0f}",
                     "Unattainable: budget spent": ci(u, "cost_rel_budget"), "Borderline: success": ci(b, "success")})
    return _tbl(pd.DataFrame(rows))


REF53 = ("[53] A. B. Tsybakov, Introduction to Nonparametric Estimation, Springer Series in Statistics, Springer New York (2009). "
         "https://doi.org/10.1007/b13794.")


def build():
    md = open(os.path.join(ROOT, "manuscript", "build", "manuscript_full.md")).read()
    md = renumber_base(md)
    for o, n in EM.USER_EDITS:
        md = sub1(md, o, n, "user edit")
    # ---- title, front matter, abstract
    md = sub1(md, "# What can a pilot set tell about a calibration learning curve? An observability limit for sample-size planning in spectroscopy",
              "# " + EI.TITLE, "title")
    md = sub1(md, EI.FRONT_OLD, EI.FRONT_NEW, "front")
    md = replace_between(md, "## Abstract", "# 1. Introduction", read("abstract.md"))
    # ---- introduction
    md = sub1(md, EI.I1_OLD, EI.I1_NEW, "I1"); md = sub1(md, EI.I2_OLD, EI.I2_NEW, "I2")
    md = replace_paragraph(md, EI.CONTRIB_START, EI.CONTRIB_NEW)
    # ---- theory
    md = replace_between(md, "## 2.4. What a pilot set can identify", "## 2.5.", read("sec24.md"))
    md = insert_before(md, "Fig. 1 summarises the workflow.", read("sec25_add.md"))
    # ---- methods
    md = sub1(md, EM.M33_OLD, EM.M33_NEW, "3.3")
    md = insert_after_paragraph(md, "For pilot sizes $n_0\\in\\{25,50,100,200\\}$", EM.M34_ADD)
    md = sub1(md, EM.M35_ANCHOR, EM.M35_NEW, "3.5")
    md = sub1(md, EM.M36_OLD, EM.M36_NEW, "3.6"); md = sub1(md, EM.SIM_OLD, EM.SIM_NEW, "sim")
    md = replace_paragraph(md, EM.CAMP_START, EM.CAMP_NEW)
    md = insert_after_paragraph(md, "**Robustness.**", EM.M36_OBS)
    md = sub1(md, EM.M37_OLD, EM.M37_NEW, "3.7")
    # ---- results
    md = insert_before(md, "## 4.1. Calibration learning curves", read("sec4_overview.md"))
    md = sub1(md, "Proposition 1 predicts that a pilot leaves the gain from additional samples undetermined unless prior information is added.",
              "⟦Propositions 1 and 2 predict that the pilot's cross-validation path leaves the gain from additional samples undetermined unless prior information is added.⟧", "4.3a")
    md = insert_before(md, "## 4.4. Forecasting accuracy", read("sec43_add.md"))
    md = insert_before(md, "## 4.7. Transfer across application families", read("sec45_pls.md") + "\n\n" + read("sec46_conditions.md"))
    md = replace_between(md, "## 4.9. Real-world case study", "## 4.10. Native spectral resolution", read("sec49_sequential.md"))
    md = sub1(md, "## 4.11. Robustness, distribution shift and ablation", "## 4.11. Robustness, model misspecification and ablation", "4.11")
    md = insert_before(md, "## 4.12. Comparison with previous work", read("sec411_add.md"))
    rec_old = md[md.index("We therefore recommend the following."):]
    rec_old = rec_old[:rec_old.index("\n\n")]
    rec_new = ("We therefore recommend the following. (i) Do not extrapolate learning curves with power-law, exponential or logarithmic fits to a small pilot. "
               "(ii) Treat the pilot's cross-validated error as the best single estimate of the current error and of the error at up to about twice the pilot size, and plan "
               "decisions that depend on the gain as staged decisions: a second batch of the same size improved every method's decisions more than any choice of forecaster did. "
               "(iii) Report the compatible set with any forecast, as an honest statement of what the pilot allows. "
               "(iv) When a gain forecast is needed for an extrapolation of about four times the pilot size or more, prefer a forecaster with an explicit structural prior (B-RPM) over the "
               "no-improvement rule; prefer a slope learned from calibrations of the same kind if they exist, and B-RPM when previous calibrations come only from other materials; recalibrate its bands on previous calibrations. "
               "⟦(v) In a sequential campaign with a required accuracy that may be unattainable, use the structural forecast to decide when to give up, which saved 91% of the budget on unattainable targets in our simulation, "
               "but not to decide whether the target will be reached: it reached attainable targets no more often than simple doubling.⟧ (vi) Draw pilots at random from the target population. A space-filling selection such as "
               "Kennard–Stone remains the right choice for building the final calibration, but not for forecasting.")
    md = sub1(md, rec_old, rec_new, "recs")
    md = replace_between(md, "# 5. Limitations", "# CRediT authorship contribution statement", read("limitations_conclusions.md"))
    md = sub1(md, "**P N Bhargav Teja:** Conceptualization, Methodology, Software, Formal analysis, Investigation, Data curation, Visualization, Writing – original draft. **[Second author]:** Validation, Writing – review & editing.",
              "**Bhargav Teja P N:** Conceptualization, Methodology, Software, Formal analysis, Investigation, Data curation, Visualization, Writing – original draft. **Vani Rajasekar:** Supervision, Validation, Writing – review & editing.", "credit")
    # ---- tables and figures
    md = md.replace("{{TABLE4}}", table4()).replace("{{TABLE5}}", table5()).replace("{{TABLE6}}", table6()).replace("FIGDIR", FIG)
    # new figure 5 (graded observability) after Figure 4
    fig4 = re.search(r"!\[\*\*Fig\. 4\.\*\*.*?\]\([^)]*Fig5_observability\.png\)\{width=16cm\}", md, re.S)
    assert fig4, "figure 4 not found"
    fig5 = ("\n\n![⟦**Fig. 5.** Graded observability. (a) Detectability weight $d_k(\\kappa)$ of a spectral mode at the pilot horizon $\\kappa_0$ and at the effective regularisation of calibrations 4 and 16 times larger, as a function of the mode variance relative to the horizon. "
            "(b) Share of the apparent error floor $N(\\kappa_0)$ that is learnable target power (large-sample fits; boxes over tasks). "
            "(c) Two-point lower bound (Proposition 2) on the worst-case log error of any forecast computed from the path, for model pairs at path distance $D=1$ and forecasts at 8 times the pilot size (boxes over tasks), and achieved level errors of the no-improvement rule and of B-RPM. "
            "(d) Information separating the same pairs: the cross-validation path ($D^2/2$) against the labelled pilot data (Kullback–Leibler divergence, nats; Gaussian designs and real pilots).⟧]"
            f"({FIG}/Fig5_graded_observability.png){{width=14cm}}")
    md = md[:fig4.end()] + fig5 + md[fig4.end():]
    # references
    md = md.rstrip("\n") + "\n\n" + REF53 + "\n"
    return md


def marks(md, clean):
    if clean:
        return md.replace("⟦", "").replace("⟧", "")
    return re.sub(r"⟦(.*?)⟧", lambda m: '[' + m.group(1) + ']{custom-style="Revised"}', md, flags=re.S)


if __name__ == "__main__":
    md = build()
    assert md.count("⟦") == md.count("⟧"), (md.count("⟦"), md.count("⟧"))
    assert "{{" not in md, re.findall(r"\{\{[^}]*\}\}", md)
    open(os.path.join(HERE, "manuscript_revised_marked_src.md"), "w").write(md)
    open(os.path.join(HERE, "manuscript_revised_clean.md"), "w").write(marks(md, True))
    open(os.path.join(HERE, "manuscript_revised_marked.md"), "w").write(marks(md, False))
    print("assembled", len(md), "chars")
