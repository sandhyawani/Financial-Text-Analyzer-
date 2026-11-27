<<<<<<< HEAD
from text_analyzer import *
from text_analyzer import run
=======
import re
import os
import sqlite3
import pandas as pd
from multiprocessing import Pool, cpu_count
from textblob import TextBlob

# =========================
# OUTPUT DIRECTORIES
# =========================
BASE_OUTPUT_DIR = "output"
CSV_FOLDER = os.path.join(BASE_OUTPUT_DIR, "csv")

os.makedirs(CSV_FOLDER, exist_ok=True)

# =========================
# FILE PATHS
# =========================
FILE_PATH = "Rich-Dad-Poor-Dad.txt"
CSV_PATH = os.path.join(CSV_FOLDER, "rich_dad_analysis_output.csv")
DB_PATH = os.path.join(CSV_FOLDER, "results_hp.db")

# =========================
# CHAPTER PATTERNS
# =========================
CHAPTER_PATTERNS = {
    0: r"^Introduction$",
    1: r"^Chapter One$",
    2: r"^Chapter Two$",
    3: r"^Chapter Three$",
    4: r"^Chapter Four$",
    5: r"^Chapter Five$",
    6: r"^Chapter Six$",
    7: r"^Chapter Seven$",
    8: r"^Chapter Eight$",
    9: r"^Chapter Nine$",
    10: r"^Final Thoughts$",
}

# =========================
# TEXT UTILITIES
# =========================
def read_text(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read().splitlines()

def clean_line(text):
    text = re.sub(r"\s+", " ", text.strip())
    return re.sub(r"[^A-Za-z0-9.,!?\'\" ]+", "", text)

def normalize(text):
    return re.sub(r"\s+", " ", text.lower().strip())

# =========================
# SENTIMENT
# =========================
def get_sentiment(text):
    polarity = TextBlob(text).sentiment.polarity
    if polarity > 0.1:
        return polarity, "Positive"
    elif polarity < -0.1:
        return polarity, "Negative"
    return polarity, "Neutral"

# =========================
# 🔥 FIXED ACTIONABILITY
# =========================
def detect_actionability(sentence):
    if re.search(r"\b(invest|save|buy|build|create|start|track|reduce|increase|focus on)\b", sentence, re.I):
        return "Actionable Advice"

    if re.search(r"\b(mindset|dream|believe|think|attitude)\b", sentence, re.I):
        return "Vague / Motivational Advice"

    return "Unclear"

# =========================
# 🔥 FIXED RISK DETECTION
# =========================
def detect_risk(sentence):
    if re.search(r"\b(quit job|borrow|loan|debt)\b", sentence, re.I):
        return "High Risk"

    if re.search(r"\b(business|invest|investment|market)\b", sentence, re.I):
        return "Medium Risk"

    if re.search(r"\b(save|budget|track expenses|emergency)\b", sentence, re.I):
        return "Low Risk"

    return "Unknown Risk"

# =========================
# 🔥 FIXED HYPE / MISLEADING
# =========================
def detect_hype(sentence):
    if (
        re.search(r"\b(always|never|everyone|no one)\b", sentence, re.I)
        and detect_actionability(sentence) != "Actionable Advice"
    ):
        return "Potentially Misleading"

    return "Normal"

# =========================
# PRACTICAL STRENGTH
# =========================
def practical_strength(sentence, base_score, sentiment_score):
    length_factor = min(len(sentence.split()) / 18, 1.5)
    sentiment_factor = 1 + abs(sentiment_score)
    return round(base_score * length_factor * sentiment_factor, 2)

# =========================
# CHAPTER DETECTION
# =========================
def detect_chapters(lines):
    current = 0
    chapters = []
    patterns = {k: re.compile(v, re.I) for k, v in CHAPTER_PATTERNS.items()}

    for line in lines:
        cleaned = clean_line(line)
        for chap, pat in patterns.items():
            if pat.match(cleaned):
                current = chap
                break
        chapters.append(current)

    return chapters

# =========================
# SENTENCE SPLIT
# =========================
def split_sentences(lines):
    sentences, chapters = [], []
    chapter_map = detect_chapters(lines)

    for line, chap in zip(lines, chapter_map):
        cleaned = clean_line(line)
        if not cleaned:
            continue

        for s in re.split(r"(?<=[.!?])\s+", cleaned):
            if len(s.split()) >= 6:
                sentences.append(s)
                chapters.append(chap)

    return sentences, chapters

# =========================
# FINANCIAL RULES
# =========================
FINANCIAL_RULES = {
    "Money Concept": (r"\b(money|income|salary|cashflow)\b", 2),
    "Assets vs Liabilities": (r"\b(asset|assets|liability|liabilities)\b", 3),
    "Investment Advice": (r"\b(invest|investment)\b", 3),
    "Wealth Creation": (r"\b(wealth|build|create)\b", 4),
}

LESSON_PATTERNS = {
    "Advice / Principle": r"\b(should|must|need to|have to|focus on)\b",
    "Cause–Effect": r"\b(because|therefore|leads to|results in)\b",
}

# =========================
# CORE PROCESSOR
# =========================
def process_sentence(args):
    idx, sentence, chapter = args
    rows = []

    polarity, sentiment = get_sentiment(sentence)
    actionability = detect_actionability(sentence)
    risk = detect_risk(sentence)
    hype = detect_hype(sentence)

    for name, (pat, score) in FINANCIAL_RULES.items():
        if re.search(pat, sentence, re.I):
            strength = practical_strength(sentence, score, polarity)

            rows.append([
                name, chapter, idx,
                sentence, score,
                sentiment, actionability,
                risk, hype, strength
            ])

    for lesson, pat in LESSON_PATTERNS.items():
        if re.search(pat, sentence, re.I):
            strength = practical_strength(sentence, 5, polarity)

            rows.append([
                "Financial Lesson",
                chapter, idx,
                sentence, 5,
                sentiment, actionability,
                risk, hype, strength
            ])

    return rows

# =========================
# ANALYSIS ENGINE
# =========================
def analyze(sentences, chapters):
    with Pool(cpu_count()) as pool:
        results = pool.map(
            process_sentence,
            [(i, sentences[i], chapters[i]) for i in range(len(sentences))]
        )

    data = [r for sub in results for r in sub]

    df = pd.DataFrame(
        data,
        columns=[
            "Category", "Chapter", "Sentence No",
            "Sentence", "Score",
            "Sentiment", "Actionability",
            "Risk Level", "Hype Flag",
            "Practical Strength"
        ]
    )

    df["Norm"] = df["Sentence"].apply(normalize)
    df.drop_duplicates(subset=["Category", "Norm"], inplace=True)
    df.drop(columns="Norm", inplace=True)

    return df

# =========================
# RUN
# =========================
def run():
    lines = read_text(FILE_PATH)
    sentences, chapters = split_sentences(lines)
    df = analyze(sentences, chapters)

    df.to_csv(CSV_PATH, index=False)

    conn = sqlite3.connect(DB_PATH)
    df.to_sql("analysis_results", conn, if_exists="replace", index=False)
    conn.close()

    print("✅ Backend FIXED: Actionable, Risky & Misleading advice now detected")
>>>>>>> 02f1854b0c835b036860b680a200cc5273b30b4b

if __name__ == "__main__":
    run()
