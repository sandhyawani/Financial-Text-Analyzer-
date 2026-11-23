import re
import os
import sqlite3
import unicodedata
from collections import Counter
from contextlib import closing
from typing import List, Tuple, Optional, Any
import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_OUTPUT_DIR = os.path.join(BASE_DIR, "output")
CSV_FOLDER = os.path.join(BASE_OUTPUT_DIR, "csv")
CHART_FOLDER = os.path.join(BASE_OUTPUT_DIR, "charts")

os.makedirs(CSV_FOLDER, exist_ok=True)
os.makedirs(CHART_FOLDER, exist_ok=True)

FILE_PATH = os.path.join(BASE_DIR, "Rich-Dad-Poor-Dad.txt")
CSV_PATH = os.path.join(CSV_FOLDER, "rich_dad_analysis_output.csv")
DB_PATH = os.path.join(CSV_FOLDER, "results_hp.db")

CHAPTER_TITLES = {
    0: "Introduction",
    1: "Lesson 1: The Rich Don't Work for Money",
    2: "Lesson 2: Why Teach Financial Literacy?",
    3: "Lesson 3: Mind Your Own Business",
    4: "Lesson 4: History of Taxes & Corporations",
    5: "Lesson 5: The Rich Invent Money",
    6: "Lesson 6: Work to Learn",
    7: "Overcoming Obstacles",
    8: "Getting Started",
    9: "Still Want More?",
    10: "Final Thoughts",
}

CHAPTER_PATTERNS = {
    0: r"^Introduction$",
    1: r"^Chapter (?:One|1)(?:\s*[:\-].*)?$",
    2: r"^Chapter (?:Two|2)(?:\s*[:\-].*)?$",
    3: r"^Chapter (?:Three|3)(?:\s*[:\-].*)?$",
    4: r"^Chapter (?:Four|4)(?:\s*[:\-].*)?$",
    5: r"^Chapter (?:Five|5)(?:\s*[:\-].*)?$",
    6: r"^Chapter (?:Six|6)(?:\s*[:\-].*)?$",
    7: r"^Chapter (?:Seven|7)(?:\s*[:\-].*)?$",
    8: r"^Chapter (?:Eight|8)(?:\s*[:\-].*)?$",
    9: r"^Chapter (?:Nine|9)(?:\s*[:\-].*)?$",
    10: r"^Final Thoughts$",
}

MIN_SENTENCE_WORDS = 3
SENTENCE_END_PATTERN = re.compile(r"""[.!?]+["')\]\u2019\u201d]*(?=\s+|$)""")
ABBREVIATION_PATTERN = re.compile(
    r"\b(?:Mr|Mrs|Ms|Dr|Prof|St|Jr|Sr|vs|e\.g|i\.e|U\.S)\.",
    re.I,
)
MOJIBAKE_MARKERS = ("Ã", "Â", "â€", "â€™", "â€œ", "ðŸ")
PRESERVED_PERIOD = "\ue000"

FINANCIAL_RULES = {
    "Money Concept": (
        r"\b(money|income|salary|cash\s*flow|paychecks?|wages?|earnings|"
        r"financial literacy|financial intelligence|budgets?|expenses?)\b",
        2,
    ),
    "Assets vs Liabilities": (
        r"\b(assets?|liabilit(?:y|ies)|debts?)\b",
        3,
    ),
    "Investment Advice": (
        r"\b(invest(?:s|ed|ing|ment|ments)?|portfolios?|dividends?|"
        r"mutual funds?|compound interest|capital gains?|stock market|"
        r"rate of return|returns? on (?:an? )?(?:investment|asset|stock|bond|capital))\b",
        3,
    ),
    "Wealth Creation": (
        r"\b(?:wealth|financial freedom|passive income)\b|"
        r"\b(?:build|builds|building|built|grow|grows|growing|grew|"
        r"create|creates|creating|created)\s+(?:(?:up|your|their|our|"
        r"his|her|a|an|the)\s+)*(?:wealth|assets?|income|business|"
        r"portfolio|financial freedom)\b|"
        r"\b(?:wealth|assets?|income|business|portfolio|financial freedom)\b"
        r"\s+(?:(?:can|may|will|should|must)\s+)?(?:be\s+)?"
        r"(?:built|grown|grew|created|increased|expanded)\b|"
        r"\b(?:wealth|assets?|income|business|portfolio|financial freedom)\b"
        r"\s+(?:can|may|will|should|must)\s+grow\b",
        4,
    ),
}

FINANCIAL_CONTEXT_PATTERN = re.compile(
    r"\b(money|cash\s*flow|income|salary|wages?|paychecks?|assets?|"
    r"liabilit(?:y|ies)|debts?|expenses?|invest(?:s|ed|ing|ment|ments)?|"
    r"portfolios?|dividends?|stocks?|bonds?|wealth|financial|business|"
    r"tax(?:es)?|corporations?|retirement|loans?|interest|profits?|"
    r"returns?|rich|poor)\b",
    re.I,
)

LESSON_PATTERNS = {
    "Rich vs Poor Comparison": (
        r"(?=.*\brich\b)(?=.*\bpoor\b)"
        r"(?=.*\b(?:while|whereas|than|unlike|but|work|think|spend|save|earn|invest)\b)"
    ),
    "Cause–Effect Explanation": (
        r"\b(because|therefore|leads? to|results? in|as a result|consequently)\b"
    ),
    "Advice / Principle": r"\b(should|must|need to|have to)\b",
    "Definition / Explanation": (
        r"\b(means that|defined as|refers to|is an? (?:asset|liability|investment))\b"
    ),
}

FIN_KEYWORDS = [
    "money", "asset", "liability", "income",
    "investment", "wealth", "business", "rich", "poor"
]

POSITIVE_LEXICON = re.compile(
    r"\b(gain|profit|profitable|grow|growth|wealthy|rich|success|successful|"
    r"opportunity|positive|increase|freedom|advantage|flourish|asset|thrive|"
    r"earn|income|reward|smart|wise|abundance|flourishing)\b",
    re.I
)

NEGATIVE_LEXICON = re.compile(
    r"\b(loss|lose|losing|debt|liability|risk|risky|poor|poverty|struggle|"
    r"failure|fail|trap|broke|bankrupt|bankruptcy|fear|danger|penalty|"
    r"expensive|burden|deficit|costly|crisis|hazard)\b",
    re.I
)

CAUTION_LEXICON = re.compile(
    r"\b(caution|beware|warn|warning|careful|mistake|avoid|gamble|speculat(?:e|ion)|"
    r"downside|obstacle|trap|doubt|hesitat(?:e|ion)|protect)\b",
    re.I
)


def read_text(path: str) -> List[str]:
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    return clean_and_split_lines(text)


def clean_and_split_lines(text: str) -> List[str]:
    if any(marker in text for marker in MOJIBAKE_MARKERS):
        try:
            text = text.encode("cp1252").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return text.splitlines()


def clean_line(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(str.maketrans({
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
        "\u2026": "...",
    }))
    text = re.sub(r"[^\w\s.,!?;:'\"()$%&+\-/]", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text.strip())


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text).casefold().strip())


def is_noise(text: str) -> bool:
    norm = normalize(text)
    return (
        re.search(r"\b(copyright|isbn|publisher)\b", norm) is not None
        or re.fullmatch(r"\d{1,4}", norm) is not None
        or norm == "rich dad poor dad"
    )


def match_chapter_heading(line: str) -> Optional[int]:
    cleaned = clean_line(line)
    cleaned = re.sub(r"\.{2,}\s*\d*\s*$", "", cleaned).strip(" .:-")
    for chapter, pattern in CHAPTER_PATTERNS.items():
        if re.fullmatch(pattern, cleaned, re.I):
            return chapter
    return None


def detect_chapters(lines: List[str]) -> List[int]:
    current = 0
    chapters = []
    for line in lines:
        heading = match_chapter_heading(line)
        if heading is not None:
            current = heading
        chapters.append(current)
    return chapters


def split_paragraph(paragraph: str):
    protected = ABBREVIATION_PATTERN.sub(
        lambda match: match.group().replace(".", PRESERVED_PERIOD),
        paragraph,
    )
    protected = re.sub(r"(?<=\d)\.(?=\d)", PRESERVED_PERIOD, protected)

    start = 0
    for boundary in SENTENCE_END_PATTERN.finditer(protected):
        sentence = protected[start:boundary.end()].replace(PRESERVED_PERIOD, ".").strip()
        if sentence:
            yield sentence
        start = boundary.end()

    remaining = protected[start:].replace(PRESERVED_PERIOD, ".").strip()
    if remaining:
        yield remaining


def split_sentences(lines: List[str]) -> Tuple[List[str], List[int]]:
    sentences, chapters = [], []
    current_chapter = 0
    paragraph_lines = []

    def flush_paragraph():
        if not paragraph_lines:
            return
        paragraph = " ".join(paragraph_lines)
        if not is_noise(paragraph):
            for sentence in split_paragraph(paragraph):
                if len(sentence.split()) >= MIN_SENTENCE_WORDS:
                    sentences.append(sentence)
                    chapters.append(current_chapter)
        paragraph_lines.clear()

    for line in lines:
        heading = match_chapter_heading(line)
        if heading is not None:
            flush_paragraph()
            current_chapter = heading
            continue

        cleaned = clean_line(line)
        if not cleaned or is_noise(cleaned):
            flush_paragraph()
            continue
        paragraph_lines.append(cleaned)

    flush_paragraph()
    return sentences, chapters


def compute_sentiment(sentence: str) -> Tuple[str, float]:
    pos_count = len(POSITIVE_LEXICON.findall(sentence))
    neg_count = len(NEGATIVE_LEXICON.findall(sentence))
    caution_count = len(CAUTION_LEXICON.findall(sentence))

    net = pos_count - neg_count
    total = pos_count + neg_count + caution_count

    if total == 0:
        return "Neutral", 0.0

    score = round(net / total, 2)
    if caution_count > 0 and pos_count == 0 and neg_count == 0:
        label = "Caution"
    elif score > 0.15:
        label = "Positive"
    elif score < -0.15:
        label = "Negative"
    elif caution_count > 0:
        label = "Caution"
    else:
        label = "Neutral"

    return label, score


def process_sentence(args: Tuple[int, str, int]) -> List[List[Any]]:
    idx, sentence, chapter = args
    rows = []
    sent_label, sent_score = compute_sentiment(sentence)

    for name, (pat, score) in FINANCIAL_RULES.items():
        if re.search(pat, sentence, re.I):
            rows.append([name, chapter, idx, "keyword", sentence, score, sent_label, sent_score])

    if FINANCIAL_CONTEXT_PATTERN.search(sentence):
        for lesson, pat in LESSON_PATTERNS.items():
            if re.search(pat, sentence, re.I):
                rows.append([
                    "Financial Lesson Explanation",
                    chapter, idx, lesson, sentence, 5, sent_label, sent_score
                ])

    return rows


def analyze(sentences: List[str], chapters: List[int], include_sentiment: bool = False) -> pd.DataFrame:
    if len(sentences) != len(chapters):
        raise ValueError("sentences and chapters must have the same length")

    results = [
        process_sentence((idx, sentence, chapters[idx]))
        for idx, sentence in enumerate(sentences)
    ]
    data = [r for sub in results for r in sub]

    columns = ["Category", "Chapter", "Sentence No", "Matched Pattern", "Sentence", "Score"]
    if include_sentiment:
        columns.extend(["Sentiment", "Sentiment Score"])
    else:
        data = [r[:6] for r in data]

    df = pd.DataFrame(data, columns=columns)

    if not df.empty:
        df["Norm"] = df["Sentence"].apply(normalize)
        df = df.drop_duplicates(subset=["Category", "Chapter", "Norm"])
        df = df.drop(columns=["Norm"])

    return df


def visualize(df: pd.DataFrame, output_dir: Optional[str] = None):
    target_dir = output_dir or CHART_FOLDER
    os.makedirs(target_dir, exist_ok=True)

    if df.empty:
        return

    cat_scores = df.groupby("Category")["Score"].sum().sort_values()
    plt.figure(figsize=(12, 6))
    cat_scores.plot(kind="barh", color="#176b52")
    plt.title("Financial Insight Score by Category")
    plt.xlabel("Total Score")
    plt.tight_layout()
    plt.savefig(os.path.join(target_dir, "category_score_bar.png"))
    plt.close()

    plt.figure(figsize=(10, 10))
    plt.pie(cat_scores, autopct="%1.1f%%", startangle=90)
    plt.legend(cat_scores.index, bbox_to_anchor=(1, 0.5))
    plt.title("Distribution of Financial Lessons")
    plt.tight_layout()
    plt.savefig(os.path.join(target_dir, "category_distribution_pie.png"))
    plt.close()

    chap_scores = df.groupby("Chapter")["Score"].sum()
    plt.figure(figsize=(12, 6))
    chap_scores.plot(marker="o", color="#0e4333")
    plt.xticks(
        range(len(CHAPTER_TITLES)),
        [CHAPTER_TITLES.get(i, f"Ch {i}") for i in range(len(CHAPTER_TITLES))],
        rotation=30, ha="right"
    )
    plt.title("Financial Lesson Density per Chapter")
    plt.ylabel("Score")
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(os.path.join(target_dir, "chapter_trend_line.png"))
    plt.close()

    lesson_df = df[df["Category"] == "Financial Lesson Explanation"]
    if not lesson_df.empty:
        pattern_counts = lesson_df["Matched Pattern"].value_counts()
        plt.figure(figsize=(12, 6))
        pattern_counts.plot(kind="bar", color="#2a8569")
        plt.title("How Financial Lessons Are Explained")
        plt.ylabel("Frequency")
        plt.tight_layout()
        plt.savefig(os.path.join(target_dir, "lesson_explanation_patterns.png"))
        plt.close()

    text = " ".join(df["Sentence"]).lower()
    word_counts = Counter(re.findall(r"\b\w+\b", text))
    freq = {word: word_counts[word] for word in FIN_KEYWORDS if word_counts.get(word, 0) > 0}

    if freq:
        plt.figure(figsize=(12, 6))
        pd.Series(freq).sort_values(ascending=False).plot(kind="bar", color="#3d997d")
        plt.title("Financial Keyword Frequency")
        plt.ylabel("Frequency")
        plt.tight_layout()
        plt.savefig(os.path.join(target_dir, "financial_keyword_frequency.png"))
        plt.close()


def run(source_file: Optional[str] = None) -> pd.DataFrame:
    target_file = source_file or FILE_PATH
    if not os.path.isfile(target_file):
        raise FileNotFoundError(f"Source file not found at {target_file}.")

    lines = read_text(target_file)
    sentences, chapters = split_sentences(lines)
    df = analyze(sentences, chapters)
    if df.empty:
        raise ValueError("No financial insights were found. Check the source text and analysis rules.")

    df.to_csv(CSV_PATH, index=False)

    with closing(sqlite3.connect(DB_PATH)) as conn:
        with conn:
            df.to_sql("analysis_results", conn, if_exists="replace", index=False)

    visualize(df)
    print("Analysis completed successfully")
    return df


if __name__ == "__main__":
    run()
