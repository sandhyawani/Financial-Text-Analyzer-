# Financial Text Analyzer

A Python project that extracts finance-related sentences from a plain-text book,
assigns explainable rule-based labels and scores, adds lexicon-based sentiment
classification, and displays the results in an interactive Streamlit dashboard
powered by Plotly.

## Requirements

- Python 3.12
- Packages listed in `requirements.txt`

## Install

```powershell
python -m pip install -r requirements.txt
```

## Run the analysis pipeline

Generates the analysis CSV, SQLite database, and reference charts:

```powershell
python text_analyzer.py
```

## Start the dashboard

```powershell
python -m streamlit run app.py
```

Open the local address printed by Streamlit (usually `http://localhost:8501`).
Keep the terminal open; press **Ctrl+C** to stop the server.

### Live upload mode

You can also **upload any `.txt` file** directly in the dashboard sidebar to run
a live analysis without re-running the CLI script. The dashboard will analyze the
uploaded text and show interactive charts, sentiment breakdown, and filterable
sentence explorer — all in-browser.

## Run tests

```powershell
python -m unittest discover -s tests -v
```

Run the classifier against the small hand-labeled synthetic evaluation set:

```powershell
python model_evaluation.py
```

## Project structure

| File | Purpose |
|------|---------|
| `text_analyzer.py` | Main analysis module — parsing, classification, sentiment, export |
| `text analyzer.py` | Thin backward-compatibility wrapper for `text_analyzer.py` |
| `app.py` | Streamlit dashboard (Plotly charts, file upload, sentiment tab) |
| `data_validation.py` | Schema enforcement for the analysis CSV |
| `model_evaluation.py` | Per-category Precision / Recall / F1 evaluation |
| `tests/` | 26 automated unit tests |

## Outputs

The analyzer writes generated files under `output/`:

- `csv/rich_dad_analysis_output.csv` — rows consumed by the dashboard
- `csv/results_hp.db` — SQLite table `analysis_results`
- `charts/` — reference PNG charts for the full analysis

## How scoring & sentiment works

**Classification** uses regular-expression rules and financial-context checks; it
does not use a trained machine-learning model. `Score` values are fixed rule
weights — not confidence estimates or financial advice.

**Sentiment** (`Positive` / `Neutral` / `Caution` / `Negative`) is classified
using a lexicon of financial positive, negative, and caution keywords. A
`Sentiment Score` between −1.0 and +1.0 reflects the net tone of the sentence.
Call `analyze(sentences, chapters, include_sentiment=True)` to include both
`Sentiment` and `Sentiment Score` columns in the output DataFrame.

A sentence may receive multiple categories, so category totals can count the same
sentence more than once.

## Project practices

The CSV and dashboard may display source sentences. Confirm that you have the
rights to use and share the source text and excerpts before publishing the project
or its outputs.
