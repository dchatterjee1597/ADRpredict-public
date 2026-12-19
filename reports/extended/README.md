# Repeated evaluation

The extension asks whether target identity improves ranking over a count of annotated targets. All four methods see the same test drugs within each split. This analysis adds controls and repeats to the [historical benchmark](../original/README.md).

| Split design | Logistic ROC-AUC | SVM ROC-AUC | Count ROC-AUC | Logistic AP gain | Count AP gain |
|---|---:|---:|---:|---:|---:|
| Original random split | 0.6316 | 0.6231 | 0.5584 | 0.0599 | 0.0244 |
| 20 random splits | 0.6482 | 0.6272 | 0.5572 | 0.0765 | 0.0272 |
| 20 grouped splits | 0.6486 | 0.6282 | 0.5523 | 0.0813 | 0.0301 |

The first row also contributes to the second. All 40 comparisons favour logistic regression over target count on mean ROC-AUC. On the original split, always predicting positive scores higher on F1 than both fitted classifiers for every reaction. The outcome prevalence averaged 80.4% there.

## Generated files

- [outcomes.csv](outcomes.csv) contains 1,600 rows, one per design, seed, model and reaction.
- [splits.csv](splits.csv) contains 160 equally weighted averages across the ten reactions.
- [summary.csv](summary.csv) contains eight averages across the seeds.
- [data.js](../../showcase/data.js) contains the versioned offline presentation payload. The last slide exports plain JSON. It includes original holdout curves, eight leading coefficients per sign where available, aggregate decision counts, coverage counts and split means.

`shared` counts test drugs with a training profile match. `gain` is AP minus test prevalence. Blank F1 cells mark the threshold-free target count comparison. See [evaluation design](../../docs/methodology.md) for interpretation and limits.
