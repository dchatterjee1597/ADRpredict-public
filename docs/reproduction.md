# Reproducing ADRpredict

Use the repository root as your working directory. The benchmark runs on CPU. The presentation and fictional demo need no accounts or database services.

## Environment

The reproduction check used Windows and CPython 3.13.12. The [constraints](../constraints.txt) pin the numerical libraries used in that run. They are not a complete operating system lockfile. Close numerical agreement is more portable than byte identity across platforms.

| Step | Windows PowerShell | macOS or Linux |
|---|---|---|
| Create an environment | `python -m venv .venv` | `python3.13 -m venv .venv` |
| Activate | `.\.venv\Scripts\Activate.ps1` | `source .venv/bin/activate` |

Install with `python -m pip install -c constraints.txt .`. You can also use the environment's Python executable directly without activation. The runner loads local source so changes to the checkout take effect immediately.

## Commands

| Command | Inputs | Effect |
|---|---|---|
| `python scripts/bundle.py` | Files in showcase only | Builds a single HTML file in build using the standard library |
| `python scripts/run.py demo` | In-memory fictional fixture | Writes three CSVs to data/demo for 64 drugs, two outcomes and two seeds per design |
| `python -m unittest discover -s tests -v` | Fixture and committed reports | Tests joins, metrics, public snapshot integrity and consistency across exported tables and curves |
| `python scripts/run.py check` | [Three local raw TSVs](data_sources.md) | Recomputes the study and compares all extended CSVs and the entire presentation data file without replacing them |
| `python scripts/run.py full` | Same three files | Rebuilds reports/extended CSVs and showcase/data.js. |
| `node tests/deck.cjs` | Playwright and Chromium | Tests the offline deck at four viewport sizes. Add `--bundle` to check the single-file build |

The demo uses fictional targets and event codes. It exercises the same join, sparse encoding, models and split logic. Its output is unrelated to the research findings. Data acquisition is separate. None of these Python workflow commands downloads datasets.

Full and check verify the three SHA-256 hashes and reproduce the original split sizes, prevalence, ROC-AUC, AP and F1 for 20 archived rows to absolute tolerance 1e-8. Check also compares generated files exactly after newline normalisation. A mismatch calls for inspecting the environment, inputs and output changes before regenerating anything. Rebuild the portable HTML after changing deck code or data.

To run browser tests, install Node and use `npm ci`, then `npx playwright install chromium`. Set CHROME_PATH to an installed Chrome executable to use it instead. Passing `--capture` saves screenshots and a print preview in build/screens. Browser tests use viewport emulation.
