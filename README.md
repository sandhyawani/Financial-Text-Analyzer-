<<<<<<< HEAD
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
=======
# 💡 Financial Advice Intelligence System (Financial Text Analyzer)

An NLP-powered text analytics and decision support system that processes financial literature—specifically Robert Kiyosaki's *Rich Dad Poor Dad*—to extract, evaluate, and classify financial advice based on actionability, risk level, sentiment, and hype.

The application uses an analytical Python backend to process text and store results in a database, alongside an interactive **Streamlit** dashboard that allows users to filter advice and download custom datasets.

---

## ⚡ Key Features

* **Text Processing & Chapter Mapping:** Parses raw book files, cleans punctuation/spacing, and automatically maps sentences back to their original chapters.
* **Sentiment Analysis:** Utilizes `TextBlob` to determine the sentiment polarity (Positive, Negative, Neutral) of each piece of advice.
* **Actionability Classification:** Classifies advice into **Actionable Advice** (specific actions like investing, saving, buying assets), **Vague/Motivational Advice** (mindset, belief), or **Unclear**.
* **Risk Level Assessment:** Evaluates sentences to flag them as **High Risk** (quitting jobs, debt/loans), **Medium Risk** (markets, business), or **Low Risk** (budgeting, tracking expenses).
* **Hype & Misleading Detection:** Automatically flags advice containing extreme qualifiers (e.g., "always", "never", "everyone") that lacks concrete action steps as **Potentially Misleading**.
* **Custom "Practical Strength" Metric:** Computes a custom score for each advice statement using a formula incorporating keyword category weights, sentence length, and sentiment polarity.
* **Streamlit Dashboard UI:** A clean, multi-column dashboard with filter cards, interactive KPI metrics, detailed tables (categorized by High-Risk, Practical, and Hype advice), and a data downloader.
* **Dual Storage:** Saves output to both a flat CSV file and a structured SQLite database (`results_hp.db`).

---

## 🛠️ Tech Stack

* **Programming Language:** Python 3.10+
* **Natural Language Processing:** `TextBlob` (for Sentiment Analysis & Tokenization)
* **Data Processing:** `Pandas` (for data manipulation and transformation)
* **Storage:** `SQLite` (for relational database storage) and `CSV`
* **Performance:** Python's native `multiprocessing` library (for multi-core sentence processing)
* **Web UI Dashboard:** `Streamlit`
* **Visualization:** `Matplotlib` (for generating analytics charts)

---

## 📂 Project Architecture

```
Financial-Text-Analyzer/
├── agile docs/            # Agile process documentations
├── output/
│   ├── csv/               # Exported CSV data (rich_dad_analysis_output.csv)
│   ├── database/          # SQLite results database (results_hp.db)
│   └── charts/            # Matplotlib visualizations (keyword frequency charts)
├── app.py                 # Streamlit frontend dashboard application
├── text analyzer.py       # Core NLP analytics and data extraction engine
├── Rich-Dad-Poor-Dad.txt  # Input raw source text document
├── requirements.txt       # Python package dependencies
└── README.md
```

---

## ⚙️ Setup & Local Installation

### Prerequisites
Ensure you have **Python 3.10+** installed on your system.

### Step 1: Clone the Repository
```bash
git clone https://github.com/sandhyawani/Financial-Text-Analyzer-.git
cd Financial-Text-Analyzer-
```

### Step 2: Set Up a Virtual Environment (Optional but Recommended)
```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS/Linux
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Required Dependencies
```bash
pip install -r requirements.txt
```
*Note: If you run into issues with TextBlob, you may need to run `python -m textblob.download_corpora` to download its NLTK components.*

### Step 4: Run the Backend Analysis Engine
First, run the Python text analyzer to process the source text file, compute metrics, and populate the CSV/SQLite database:
```bash
python "text analyzer.py"
```
You should see: `✅ Backend FIXED: Actionable, Risky & Misleading advice now detected`.

### Step 5: Launch the Streamlit Dashboard
Run the frontend server:
```bash
streamlit run app.py
```
This will automatically open the web application in your default browser at **`http://localhost:8501`**.

---

## 📄 Agile Methodology
This project follows basic Agile Software Development principles:
* **Product Backlog:** Defines user stories and planned features.
* **Sprint-Based Development:** Organized cycles of implementation.
* **Retrospectives:** Review logs to analyze improvements.

All agile artifacts (backlogs, sprint planning, and retrospective notes) are available in the [agile docs/](agile%20docs/) directory.

---

## 📜 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
>>>>>>> 02f1854b0c835b036860b680a200cc5273b30b4b
