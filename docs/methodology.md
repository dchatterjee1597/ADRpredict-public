# Evaluation design

## What is being predicted?

For each of ten side effects, rank drugs by whether SIDER records the association. A positive indicates a recorded pair. A zero means no record in the selected data. Neither a probability of harm nor event incidence follows from that encoding.

The original project selected common outcomes using the full mapped cohort. The extension fixes those ten outcome names from [the archived table](../reports/original/results_baselines.csv). Reusing that list supports historical comparison. It does not give an independent estimate for rare events or newly selected outcomes.

## Building the cohort

[cohort.py](../src/adr_predictor/cohort.py) reads headerless SIDER tables. It groups by flat identifier and normalises names by lowercasing, replacing punctuation with spaces and collapsing whitespace. Only the drug name in the DrugCentral interaction table participates. No target name, structure identifier inference or fuzzy match can supply a missing name. Multiple candidate IDs are excluded.

| Stage | Count | Unit |
|---|---:|---|
| SIDER associations before filtering | 309,849 | Source rows |
| SIDER keys | 1,430 | Distinct flat identifiers |
| Unique name matches | 930 | Keys with one DrugCentral ID |
| Unmatched | 500 | Keys with no match |
| Ambiguous | 0 | Keys with multiple candidates |
| Model cohort | 895 | Distinct DrugCentral IDs |

Twenty-nine DrugCentral IDs have multiple SIDER keys. Combining their positive associations accounts for the difference of 35 keys. All 895 drugs have features. The 65.0% match rate uses 1,430 as its denominator. The 34.6% overlap with DrugCentral uses 2,587 as its denominator. A unique name match still allows errors in chemical identity, including salts and stereoisomers.

For this extension, column four of the SIDER event file must be PT (preferred term). Column five supplies the selected concept code. Repeated pairs count once. A matched drug with no selected positives retains an all-zero label row. The historical cleaning step also admitted lower-level terms and fallback strings. Reproducing the original scores after restricting term level is specific to these outcomes and inputs.

Each drug has a sparse binary vector of normalised target names. The vocabulary spans 2,156 columns across 2,587 drugs, with 1,511 active in the matched cohort. The vocabulary uses no outcomes. Neither species nor action type restricts the rows. Several names represent composite targets. A column is an annotation, not necessarily a distinct human protein.

## Comparisons

[evaluation.py](../src/adr_predictor/evaluation.py) trains one classifier per outcome and uses the same held-out drugs for all four methods within each split.

| Method | Ranking score | Positive decision |
|---|---|---|
| Logistic regression | Class-balanced liblinear logistic score | At least 0.5 |
| Linear SVM | Class-balanced LinearSVC decision margin | At least zero |
| Target count | Number of active target features | No threshold |
| Always positive | Constant one | Every drug |

Both estimators use C = 1 and model seed 1337. No tuning uses the test scores. The original best-per-ADR table selected winners on the holdout and remains descriptive. The extension reports both models throughout. Coefficients describe conditional association. Correlated features can share or exchange weight.

### Two split designs

- **Random drugs** use an 80/20 shuffle of lexicographically sorted DrugCentral IDs. Seed 1337 reproduces the 716/179 original split. Twenty-six test drugs have an identical target profile in training.
- **Grouped profiles** hold out 20% of the 795 distinct profiles with GroupShuffleSplit. A group key is the decimal list of sorted active column indices. This encoding preserves the original review's group ordering. Test sizes vary because profile sizes vary. No identical profile crosses the boundary. This does not exclude related compounds or drugs in the same therapeutic class.

Both designs use seeds 1337 through 1356 inclusive. A split missing either class in any outcome stops the run. No seeds are discarded. Each metric averages the ten outcomes equally within a split, then averages the 20 splits equally for each design. Repeated samples share drugs and labels. These comparisons describe split sensitivity and do not establish external validity or statistical significance.

### Reading the metrics

- ROC-AUC is the probability that a recorded positive ranks above an unrecorded example, with half credit for ties.
- Average precision (AP) sums precision weighted by increases in recall. The archive calls this `pr_auc`. The new implementation uses the same scikit-learn average precision function. The curve uses a step plot.
- AP gain subtracts the fraction of positives in that outcome's test set. A constant ranking has AP equal to prevalence. This is a reference value, not a claim about the exact finite-sample expectation of every random ordering.
- F1 is the harmonic mean of precision and recall. Always predicting positive gives 2p/(1+p) at prevalence p. Compute it per outcome before averaging. Missing F1 means no decision threshold was defined.

The presentation shows aggregate decisions on the original holdout at the logistic threshold of 0.5. The model scores lack calibration for patient use.

## What would strengthen the study?

Predefine the target outcomes and validate on a separately collected cohort. Review merged identities and compare species-specific feature definitions. Test whether drug class and annotation density account for the observed ranking advantage. Use independent validation data before choosing thresholds for a particular application.
