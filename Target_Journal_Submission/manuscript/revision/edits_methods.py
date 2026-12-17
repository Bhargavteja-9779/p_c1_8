"""Revision edits to Sections 2.5 (figure sentence), 3 (Methods) and the user's own wording changes of the submitted version."""

# --- wording changes made by the authors in the submitted version (carried over unchanged) ---------------------------------------
USER_EDITS = [
    ("B-RPM was specified, implemented and committed to the project repository before any forecast of the final re-analysis was inspected, with hypotheses HB1–HB4 fixed in advance (Supplementary Material, B-RPM addendum).",
     "B-RPM was specified, implemented and its specification dated before any forecast of the final re-analysis was inspected, with hypotheses HB1–HB4 fixed in advance (Supplementary Note 2)."),
    ("were specified and committed before any forecast of the re-analysis was inspected:", "were specified and recorded before any forecast of the re-analysis was inspected:"),
    ("was committed before these runs.", "was recorded before these runs."),
    ("we fixed and committed a confirmatory test (HC1) before running the other 32 tasks: at native resolution, B-RPM has a lower level error than FLAT on the held-out tasks (Supplementary Material, addendum 2).",
     "we fixed and recorded a confirmatory test (HC1) before running the other 32 tasks: at native resolution, B-RPM has a lower level error than FLAT on the held-out tasks (Supplementary Note 3)."),
    ("A single command (`run_all.py`) downloads nothing silently, runs all experiments with deterministic seeds and regenerates every table, figure and number from machine-readable outputs. Computations ran on a 4-core CPU without a GPU.",
     "All experiments use fixed random seeds, and every table, figure and number was generated from the stored results of these experiments. Computations ran on a 4-core CPU without a GPU."),
    ("The code that reproduces every number, table and figure of this article (one-command rerun) will be made available on request.",
     "The code that reproduces every number, table and figure of this article will be made available on request."),
]

# --- Section 3.3: the number of PLS latent variables (reviewer 1) ----------------------------------------------------------------
M33_OLD = "The expected curve was estimated from 30 ($n\\le400$), 16 ($n\\le1600$) or 8 repetitions."
M33_NEW = (M33_OLD + " ⟦The cap of 30 latent variables is an upper bound chosen so that cross-validation is not truncated at the calibration sizes "
           "at which forecasts are made: the number selected averaged 7.0, 9.4, 11.2 and 14.0 at $n=25$, 50, 100 and 200, and the cap was reached in 1–2% of "
           "the fits up to $n=200$. It binds at large sizes (5%, 17%, 36%, 70% and 86% of the fits at $n=400$, 800, 1600, 3200 and 6400). Under caps of "
           "10, 15 and 20 latent variables the median change of the PLS log-RMSEP was at most 0.03 in absolute value up to $n=400$ and, at $n=6400$, "
           "+0.142, +0.080 and +0.040 (Supplementary Table S32). The PLS ground truth at the largest sizes is therefore slightly conservative.⟧")

# --- Section 3.4: PLS endpoint --------------------------------------------------------------------------------------------------
M34_ADD = ("⟦**PLS ground truth.** To forecast the learning curve of PLS calibrations directly from the pilot, the pilot's own PLS cross-validated error "
           "(1–30 latent variables, grouped 10-fold, identical seeds) replaces the ridge cross-validated error as the anchor, and each forecaster supplies "
           "the gain: $\\widehat{\\log\\mathrm{RMSEP}}_{\\mathrm{PLS}}(n)=\\log\\mathrm{RMSECV}_{\\mathrm{PLS}}(\\text{pilot})+[\\widehat{\\ell}(n)-\\log\\mathrm{RMSECV}_{\\mathrm{ridge}}(\\text{pilot})]$, "
           "where $\\widehat{\\ell}(n)$ is the forecaster's ridge forecast. The target is the stored expected PLS RMSEP at $n$, and the level and gain endpoints "
           "are computed as above. Using the ridge forecast unchanged as the PLS forecast is reported as the *direct* variant. This analysis covers the first "
           "ten pilots of the first split of every task at each pilot size and the 33 tasks whose raw spectra could be re-processed (the tablet and CGL "
           "archives were not reachable when the analysis was run).⟧")

# --- Section 3.5: new forecaster -------------------------------------------------------------------------------------------------
M35_ANCHOR = "- **FLAT**, the pilot's cross-validated error (no improvement), and **DF-OLS**, a classical fixed-complexity formula."
M35_NEW = (M35_ANCHOR + "\n⟦- **B-RPM-ML**, a comparator that uses the labelled pilot data more fully than the path: the likelihood of $(r,\\eta)$ is the marginal "
           "likelihood of the centred pilot reference values under the Gaussian-coefficient model of Proposition 3 (level $V$ profiled out), with the same prior, "
           "family and posterior grid as B-RPM. It is evaluated on the first ten pilots of the first split of each task (33 tasks).⟧")

# --- Section 3.6: design history, simulations, campaigns, observability numerics --------------------------------------------------
M36_OLD = "The leave-one-source-out recalibration of the B-RPM bands (Section 4.8) was added after HB3 had failed and is labelled post hoc."
M36_NEW = ("The leave-one-source-out recalibration of the B-RPM bands (Section 4.8) was added after HB3 had failed and is labelled post hoc. "
           "⟦(4) The revision after peer review added the analyses of Sections 4.3, 4.5, 4.6, 4.9 and 4.11. The design of the sequential study (targets, "
           "attainability classes, policies, stopping rules and parameters) was written and recorded before any of its outcomes were computed "
           "(Supplementary Note 5); the other additions are exploratory.⟧")

SIM_OLD = ("B-RPM was given the real-data prior, which is approximately correct for $r=0.5$ and wrong for $r=2$.")
SIM_NEW = (SIM_OLD + " ⟦Stress scenarios violate the alignment family: the three leading modes carry 30 times the variance and no signal (scatter), the signal is "
           "confined to modes 15–60 (band) or 60–150 (tail, with scatter), or target power rises towards the weakest modes ($r=-0.5$); pilots of 30, 60 and 120 samples "
           "and noise fractions 0.1 and 0.3, 30 pilots each, with the same Monte-Carlo ground truth.⟧")

CAMP_START = "**Campaign-planning case study.**"
CAMP_NEW = ("⟦**Sequential campaigns.** For the 24 tasks whose ground truth reaches at least 800 samples, 20 nested campaigns per task were simulated on random "
            "permutations of the pool (calibration sets on a $\\sqrt2$ grid from 25 samples to the budget $N_{\\max}$, each set containing the previous one). Targets were "
            "set independently of the learning curve as required RPD values of 1.5, 2, 2.5, 3 and 4 and classified as attainable, unattainable or borderline from the "
            "ground-truth curve (Section 4.9). Policies stop at the first cross-validated success, give up when the budget is exhausted or when a futility rule fires, and are "
            "compared by the probability that the realised test RMSEP meets the target, the share of the budget spent and the reference analyses relative to the oracle; "
            "tasks are the unit of resampling.⟧")

M36_OBS = ("⟦**Observability numerics.** For every task, the large-sample fit supplies the model $(s,\\sigma^2)$ and the eigen-spectrum of the pool. For each pilot size, the "
           "alternative model re-assigns target power to noise, weakest modes first, until the Mahalanobis distance between the expected paths (B-RPM likelihood, level "
           "profiled, empirical path variance of the pilots) equals $D\\in\\{0.5,1,1.5,2,3\\}$; the two models' forecasts of the log-RMSEP at 4, 8 and 16 times the pilot size give $\\delta$ "
           "and the bound of Proposition 2. The divergence of Proposition 3 is computed for $D=1$ for Gaussian designs with the pool spectrum and for real pilots (identical seeds "
           "to the main experiment), minimised over a common scale of the alternative's powers.⟧")

# --- Section 3.7 ---------------------------------------------------------------------------------------------------------------
M37_OLD = "both levels are reported."
M37_NEW = ("both levels are reported. ⟦For the sequential campaigns, outcomes are averaged over the 20 campaigns of each task and cell, tasks are resampled in a cluster "
           "bootstrap (4000 resamples) and paired differences between policies are tested with Wilcoxon signed-rank tests on task means.⟧")
