⟦**Overview of the outcomes.** Table 2 states, for each question the study addresses, what was found and where it is reported. The results do not show that B-RPM is the most accurate forecaster. They show where a pilot's information ends, what a structural prior adds beyond it, and in which decisions that addition matters.⟧

⟦**Table 2.** Key outcomes. Level and gain errors are task-level mean absolute log errors (Section 3.4); "tasks better" counts tasks in which B-RPM is more accurate than the reference.⟧

| Question | Outcome | Sec. |
|:--------------------------------------|:------------------------------------------------------------------------------------------|:----------|
| Does the theory describe learning curves? | Yes: mean absolute log error 0.130 (ridge) and 0.153 (PLS) over 38 tasks; across-$n$ spread of the κ-collapse 0.037 | 4.1 |
| How much can the pilot's cross-validation path not determine? | Real but modest: in 25-sample pilots a median 22% of the error floor is learnable signal; the two-point bound is 0.068 (25 samples) and 0.016 (200 samples) log units | 4.3 |
| Do the labelled pilot data hold more than the path? | Yes, 2.3–9.7 times more divergence between a pair of models; a full-data marginal likelihood (B-RPM-ML) did not forecast better (level 0.302 vs 0.247, gain 0.207 vs 0.199) | 4.3 |
| Is B-RPM more accurate than the pilot's own error on the RMSEP level? | No: 0.282 vs 0.262 (ridge), 0.253 vs 0.237 (PLS); HB2 not met | 4.4, 4.5 |
| Does it forecast the gain better than the no-improvement rule? | Yes: +0.079 (30 of 38 tasks) for ridge, +0.096 (29 of 33) for PLS; at extrapolation of eight times or more, in every task | 4.4–4.6 |
| Does it beat a transferred slope? | Only with a cross-family prior and on the level (+0.101 vs SLOPE-T-LOFO); on the gain it is equivalent (HB1 not confirmed), and a same-family slope is better | 4.4, 4.7 |
| Are its uncertainty statements reliable? | Raw 80% bands covered 55% (HB3 not met); the compatible set covered 91% (HB4 met); recalibrated bands 79% (post hoc) | 4.8 |
| Does it help at native spectral resolution? | Not confirmed (HC1): 0.283 vs 0.266 for the no-improvement rule | 4.10 |
| Does it make campaigns reach their target more often? | No: 68% vs 72% for doubling on attainable targets | 4.9 |
| Does it make campaigns cheaper? | Yes, on unattainable targets: 8% of the budget spent vs 99% for doubling and 19% for a plateau rule | 4.9 |
| Is it robust to scatter and band-limited signals? | Errors rise moderately and stay below those of the no-improvement rule; the compatible set covers 98–100% in simulation | 4.11 |
