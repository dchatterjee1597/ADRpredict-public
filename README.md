# ADRpredict

**Do the identities of a drug's targets help predict which side effects a database lists for it?**

Across 895 drugs and ten common reactions, logistic regression ranked recorded associations better than simply counting targets. Mean ROC-AUC reached **0.649 versus 0.552** when drugs with identical target profiles stayed together. The improvement was modest. The study evaluates database records, not individual patient risk.

[Explore the interactive presentation](https://dchatterjee1597.github.io/ADRpredict-public/) · [Offline HTML](https://github.com/dchatterjee1597/ADRpredict-public/releases/download/v0.2.0/ADRpredict.html) · [PDF](https://github.com/dchatterjee1597/ADRpredict-public/releases/download/v0.2.0/ADRpredict.pdf) · [Original study](reports/original/README.md) · [Extended results](reports/extended/README.md) · [Methods](docs/methodology.md)

![Paired ROC-AUC results for logistic regression and target count across 20 grouped splits](docs/preview.png)

## Explore the results

Download the repository and open [showcase/index.html](showcase/index.html) in a browser. GitHub displays the HTML source. The local copy runs offline. Use the arrow keys or section menu to navigate, choose **Read all** for a continuous article, or print the eight slides. To create a single portable copy, run `python scripts/bundle.py` and open `build/ADRpredict.html`.

Try comparing nausea and diarrhoea. Nausea scores higher on average precision, but it also appears in nearly 90% of test drugs. Advantage over prevalence reverses the comparison.

| Reaction | Average precision | Test prevalence | Gain |
|---|---:|---:|---:|
| Nausea | 0.933 | 0.899 | +0.033 |
| Diarrhoea | 0.875 | 0.782 | +0.093 |

These are logistic regression results from the original 179-drug holdout. Gains use unrounded values. On that split, predicting every association as positive beats both fitted classifiers on F1 for all ten reactions. A constant score cannot rank drugs. The distinction matters when choosing an evaluation metric.

## Run a fictional example

Use Python 3.13 in an activated virtual environment. No research datasets are needed for the demo or tests.

```sh
python -m pip install -c constraints.txt .
python scripts/run.py demo
python -m unittest discover -s tests -v
```

The demo generates fictional drug records, matches names and trains both models alongside the controls. Inspect `data/demo/summary.csv`. Demo runs leave the research presentation unchanged.

## Reproduce the study

The [input guide](docs/data_sources.md) identifies the three local files and their checksums. With those inputs, run `python scripts/run.py check` for a read-only comparison or `python scripts/run.py full` to regenerate the extended tables and presentation data. See [setup and verification](docs/reproduction.md) for Windows, Linux and macOS instructions, browser tests and the offline bundle.

- [Cohort construction](src/adr_predictor/cohort.py) matches SIDER names to DrugCentral and encodes binary targets and preferred-term labels.
- [Evaluation](src/adr_predictor/evaluation.py) compares logistic regression, a linear SVM and two controls across 20 random and 20 grouped splits.
- [Archived results](reports/original/) preserve the original holdout metrics. [Extended tables](reports/extended/) report all models and outcomes, including the weaker results.

The ten common reactions came from the original cohort. Missing records leave the true outcome uncertain. Name matching, reporting patterns and shared drug classes may all affect the observed signal. Repeated splits of a single cohort cannot establish external validity.

## Background

Debaditya Chatterjee developed the original project for the Biotecnika AI/ML in Bioinformatics programme. This portfolio edition adds the controlled comparisons, repeated evaluation and interactive presentation. OpenAI Codex assisted with implementation and verification. SIDER and DrugCentral retain their respective terms. Raw data are excluded.

## Rights and sources

Copyright © 2026 Debaditya Chatterjee. **All rights reserved** for original contributions. See [LICENSE](LICENSE), [third-party notices](THIRD_PARTY_NOTICES.md), [references](docs/references.md) and [distribution policy](docs/publication_policy.md).
