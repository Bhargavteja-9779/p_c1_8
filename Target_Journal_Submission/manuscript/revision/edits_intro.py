"""Revision edits to the front matter and the Introduction. ⟦ ⟧ marks new or changed text (highlighted in the marked-up manuscript)."""

TITLE = ("What can a pilot set tell about a calibration learning curve? An observability limit of the cross-validation path for "
         "sample-size planning in spectroscopy")

FRONT_OLD = """P N Bhargav Teja^a,\\*^, [Second author]^b^

^a^ [Department, Institution, City, Country]

^b^ [Department, Institution, City, Country]

\\* Corresponding author: P N Bhargav Teja, [e-mail]"""
FRONT_NEW = """Bhargav Teja P N^1^, Vani Rajasekar^1,\\*^

^1^ School of Computer Science and Engineering, Vellore Institute of Technology, Vellore.

\\* Corresponding author: Vani Rajasekar (e-mail: vani.rajasekar@vit.ac.in)."""

I1_OLD = ("*how many calibration samples are needed to reach a target prediction error, and is that target achievable at all with a linear "
          "calibration?*")
I1_NEW = (I1_OLD + " ⟦The target is not a free parameter of the method. It comes from the intended use of the calibration, for example a tolerance "
          "set by a specification or a regulatory limit, or a performance class such as a ratio of performance to deviation (RPD, the standard "
          "deviation of the reference values divided by the RMSEP) of 2 for screening or 3 for quality control. It is therefore fixed before the "
          "learning curve is known, and it may be unreachable, because reference-method error and non-linearity impose an error floor below "
          "which no linear calibration can go. A planning method has to say how many samples a reachable target needs and, equally, that a target "
          "is unreachable, so that the campaign can be stopped or the target relaxed before most of the reference work has been paid for.⟧")

I2_OLD = ("No study has asked which part of a calibration learning curve a pilot set can determine at all. The question matters because planning "
          "methods are judged by how well they extrapolate, and a method that extrapolates well on one application can fail on another for "
          "reasons that remain invisible without such an analysis.")
I2_NEW = ("⟦What has not been established is which features of a calibration's learning curve beyond the pilot size are determined by the "
          "information in the pilot, and which are fixed only by assumptions that the pilot cannot test. Three features have to be distinguished: "
          "the *level* (the error at the pilot size), the *gain* (the decrease of the error between the pilot size and a larger calibration) and the "
          "*floor* (the error that no calibration size removes). The level is estimated by the pilot's own cross-validation. We ask whether the pilot "
          "also determines the gain and, if it does not, how much forecast error is unavoidable for a forecaster that uses the pilot's "
          "cross-validation path and how much of it the labelled pilot data could remove. We call a limit of this kind an *observability limit*.⟧ "
          "The question matters because planning methods are judged by how well they extrapolate, and a method that extrapolates well on one "
          "application can fail on another for reasons that remain invisible without such an analysis.")

CONTRIB_START = "This paper makes three contributions."
CONTRIB_NEW = r"""⟦This paper makes four contributions.⟧ ⟦(i) **A graded observability limit for the cross-validation path.** For ridge calibration, a spectral mode of variance $\lambda_k$ changes the pilot's expected error path through a detectability weight $d_k(\kappa)\in(0,1)$ that tends to zero as $\lambda_k/\kappa_0\to0$, where the observability horizon $\kappa_0$ is set by the pilot size $n_0$ and the eigen-spectrum (Proposition 1). There is no threshold between detectable and undetectable modes. Target power in weak modes can be exchanged for noise at a path change below the sampling noise of the path while changing the error of a larger calibration, and a two-point bound (Proposition 2) gives the worst-case error that no forecast computed from the path can avoid. A *compatible set* of learning curves makes the limit visible for every pilot, and an *information fraction* measures how much the pilot adds to the prior about the future gain. We state the scope of the result exactly: it concerns the cross-validation path, not the labelled pilot data (Proposition 3 and Section 4.3), and it is a statement about stability, not about algebraic identifiability.⟧ (ii) **Bayesian regularisation-path matching (B-RPM).** Instead of assuming a curve shape, B-RPM places a transferable prior on two structural parameters of the deterministic-equivalent risk, the alignment exponent and the noise fraction, learned from previous calibrations of other materials. It combines this prior with the pilot's exact leave-one-group-out regularisation path and the eigen-spectrum of the task's own unlabelled spectra, and returns a posterior-predictive learning curve in a fraction of a second. ⟦(iii)⟧ **A leakage-free benchmark on 38 calibration tasks** from eight data sources (soils, mango fruit, diesel fuel, pharmaceutical tablets, meat and designed mixtures). It includes a pre-specified first design, a pre-specified evaluation of B-RPM (hypotheses fixed before results were seen), a controlled simulation, group-disjoint repeated splits and a transfer test in which priors come from a different application family. ⟦It now also forecasts the learning curves of PLS calibrations directly from the pilot, compares B-RPM with a full-data marginal-likelihood variant, and stresses the method with simulated scatter and band-limited signals.⟧ ⟦(iv) **Nested sequential campaigns.** Calibration campaigns with nested calibration sets and accuracy targets that are set independently of the learning curve, including targets that cannot be reached, are used to compare a B-RPM-guided planner with simple sequential strategies in terms of the reference analyses bought and the probability of reaching the target.⟧

⟦The main results are as follows. The theory reproduces ridge and PLS learning curves. The observability limit is real but modest in size: the worst-case log error that the path imposes is at most 0.07 for a 25-sample pilot, well below the level errors of 0.33–0.35 that the forecasters achieve at that pilot size, so most of the error on the RMSEP level comes from the noise in the pilot's own cross-validated error, which no forecaster removes. B-RPM does not improve on the pilot's own cross-validated error on the RMSEP level (0.282 vs 0.262 for ridge, 0.253 vs 0.237 for PLS), and four of the five pre-specified confirmatory hypotheses were not confirmed. It does forecast the gain better than the no-improvement rule (by 0.079 on average, in 30 of 38 tasks, and in all 31 tasks that reach an eightfold extrapolation), it keeps its accuracy with a prior from other application families where a transferred slope does not, and in sequential campaigns it recognises unattainable targets early, spending 8% of the budget on them where doubling spends 99%. It does not raise the probability of reaching an attainable target above that of simple doubling.⟧"""
