# CHANGELOG

_Created 2026-11-15._

## 2026-11-21/22
- Novelty upgrade: Proposition 1 (observability horizon), compatible set, information fraction, B-RPM (pre-specified, HB1-HB4).
- Full v2 pipeline re-run on re-downloaded data; analysis-stage fixes (split-0 truth, ratio>=2 endpoints, provenance sources).
- Robustness stage fixed (baselines were missing) and extended with B-RPM; simulation with B-RPM.
- Staged-decision analysis; per-task absolute bias; within-n0 information fraction.
- Manuscript rebuilt (new Results/Discussion, abstract, highlights, cover letter, graphical abstract); 14 verified references added.

## 2026-11-22 (final pre-submission checks)
- Reference list: author-name style unified (initials), published proceedings versions added for arXiv preprints,
  corrected entries (Frank, Savitzky, Loureiro, Wilcoxon pages, Riley volume, Vander Heyden).
- Theory: Proposition 2 set as its own paragraph; max/min over the finite model set; punctuation of Eq. (6).
- Text: circular cross-reference (Sections 4.4/4.6) and duplicated parentheses removed; cover letter hypothesis count
  aligned with abstract (four of five); AI-use declaration aligned with the Elsevier template.
- Supplementary notes and code comments: internal process references removed; leakage-audit "verified by" column neutral.
- Document properties set to the corresponding author; internal review material removed from the submission folder.
- PDF rendering: equations require LibreOffice Math (apt-get install libreoffice-math); superscript asterisks use U+2217.
- New: manuscript/build/build_package.py -> submission_package/ACA_Submission.zip (all files for Editorial Manager).

## 2026-12-17 (revision after reviews, ACA-26-5781)
- Theory: Proposition 1 graded (d_k in (0,1)), Remark (identical noiseless paths => identical models; observability = stability),
  Proposition 2 = two-point (Le Cam) lower bound, Proposition 3 = data-level KL; all claims scoped to the cross-validation path.
- New code: `models/observability.py`, `models/bayes_ml.py`, experiments `observability_analysis`, `pls_forecast`, `brpm_ml`,
  `simulation_misspec`, `sequential`, `sequential_analysis`, `conditions_analysis`, `figures_revision`; tests (30 pass).
- New results: tables TR1-TR6b, `results/sequential/`, figures Fig5_graded_observability, Fig9_sequential_campaigns.
- Single-shot campaign case study replaced by nested sequential campaigns with independent, partly unattainable targets.
- Manuscript rebuilt on the submitted version (author edits kept): new abstract/introduction/Section 2.4/Sections 3.3-3.7/4.3-4.11,
  Tables 2, 4, 5, 6, Figures 5 and 8, reference [53]; supplement Tables S31-S38 and Note 5; graphical-abstract text updated.
- New: `manuscript/revision/` (assembly, QA, builders), `submission_package_revision/ACA-26-5781_Revised_Submission.zip`.
