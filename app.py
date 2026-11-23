import os
import re

import pandas as pd
import plotly.express as px
import streamlit as st

from data_validation import load_analysis_csv

st.set_page_config(
    page_title="Financial Text Analyzer",
    page_icon="📊",
    layout="wide"
)

st.markdown("""
<style>
:root {
    --ink: #172b26;
    --muted: #71817a;
    --green: #176b52;
    --mint: #e8f4ee;
    --line: #e5ece7;
}
.stApp {
    background: linear-gradient(180deg, #f3f8f4 0%, #fbfcfa 360px, #fbfcfa 100%);
    color: var(--ink);
    font-family: 'Segoe UI', sans-serif;
}
.block-container { max-width: 1440px; padding-top: 2rem; padding-bottom: 3rem; }
[data-testid="stSidebar"] {
    background: #f2f7f3;
    border-right: 1px solid var(--line);
}
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: var(--ink);
    font-family: 'Segoe UI', sans-serif;
}
.hero {
    padding: 2rem 2.2rem;
    margin-bottom: 1.5rem;
    border: 1px solid #dcebe1;
    border-radius: 22px;
    background: linear-gradient(120deg, #e8f4ee 0%, #f8f7ed 100%);
}
.eyebrow {
    margin: 0 0 .45rem;
    color: var(--green);
    font-size: .75rem;
    font-weight: 700;
    letter-spacing: .13em;
    text-transform: uppercase;
}
.hero h1 {
    margin: 0;
    color: var(--ink);
    font-size: clamp(2rem, 4vw, 3.1rem);
    font-weight: 800;
    letter-spacing: -.05em;
    line-height: 1.12;
}
.hero p { margin: .7rem 0 0; color: #53675e; font-size: 1rem; }
.section-heading {
    margin: .25rem 0 .2rem;
    color: var(--ink);
    font-size: 1.35rem;
    font-weight: 700;
}
.section-caption { margin-bottom: 1rem; color: var(--muted); font-size: .92rem; }
[data-testid="stMetric"] {
    padding: 1rem 1.2rem;
    border: 1px solid var(--line);
    border-radius: 16px;
    background: #fff;
    box-shadow: 0 5px 18px rgba(30,65,48,.045);
}
[data-testid="stMetricLabel"] p  { color: var(--muted); font-weight: 500; }
[data-testid="stMetricValue"]    { color: var(--green); font-weight: 800; }
.stTabs [data-baseweb="tab-list"] { gap: .45rem; }
.stTabs [data-baseweb="tab"] {
    border-radius: 10px 10px 0 0;
    padding: .5rem 1.1rem;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)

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

SENTIMENT_COLORS = {
    "Positive": "#2ecc71",
    "Neutral":  "#95a5a6",
    "Caution":  "#f39c12",
    "Negative": "#e74c3c",
}

CATEGORY_COLORS = [
    "#176b52", "#2a8569", "#3d997d", "#6bbba5",
    "#a0d4c4", "#0e4333",
]

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CSV = os.path.join(BASE_DIR, "output", "csv", "rich_dad_analysis_output.csv")


@st.cache_data(show_spinner="Analyzing uploaded text…")
def analyze_uploaded(raw_text: str) -> pd.DataFrame:
    import sys
    sys.path.insert(0, BASE_DIR)
    import text_analyzer as ta

    lines = ta.clean_and_split_lines(raw_text)
    sentences, chapters = ta.split_sentences(lines)
    if not sentences:
        return pd.DataFrame()
    return ta.analyze(sentences, chapters, include_sentiment=True)


@st.cache_data(show_spinner="Loading analysis data…")
def load_default_csv() -> pd.DataFrame:
    return load_analysis_csv(DEFAULT_CSV)


with st.sidebar:
    st.markdown("## 📂 Data Source")
    source_mode = st.radio(
        "Choose data source",
        ["Use pre-analyzed CSV", "Upload a text file for live analysis"],
        index=0,
    )

    uploaded_file = None
    if source_mode == "Upload a text file for live analysis":
        uploaded_file = st.file_uploader(
            "Upload a .txt file",
            type=["txt"],
            help="Upload any plain-text financial document to run a live analysis.",
        )

    st.markdown("---")
    st.markdown("## 🎛️ Filters")


df_raw = None
has_sentiment = False
load_error = None

if source_mode == "Upload a text file for live analysis":
    if uploaded_file is not None:
        raw_text = uploaded_file.read().decode("utf-8", errors="replace")
        df_raw = analyze_uploaded(raw_text)
        has_sentiment = "Sentiment" in df_raw.columns if df_raw is not None else False
        if df_raw is not None and df_raw.empty:
            load_error = "No financial sentences were found in the uploaded file."
    else:
        st.info("👈 Upload a plain-text (.txt) file in the sidebar to run live analysis.")
        st.stop()
else:
    if os.path.isfile(DEFAULT_CSV):
        try:
            df_raw = load_default_csv()
            has_sentiment = "Sentiment" in df_raw.columns
        except ValueError as err:
            load_error = str(err)
    else:
        load_error = (
            "Pre-analyzed CSV not found. Run `python text_analyzer.py` first, "
            "or upload a file above."
        )

if load_error:
    st.error(load_error)
    st.stop()

all_categories = sorted(df_raw["Category"].unique())
all_chapters   = sorted(df_raw["Chapter"].unique())
chapter_labels = {c: CHAPTER_TITLES.get(int(c), f"Chapter {c}") for c in all_chapters}

with st.sidebar:
    category_filter = st.multiselect(
        "Categories",
        options=all_categories,
        default=all_categories,
    )
    chapter_filter = st.multiselect(
        "Chapters",
        options=all_chapters,
        default=all_chapters,
        format_func=lambda c: chapter_labels[c],
    )
    if has_sentiment:
        sentiment_filter = st.multiselect(
            "Sentiment",
            options=["Positive", "Neutral", "Caution", "Negative"],
            default=["Positive", "Neutral", "Caution", "Negative"],
        )
    else:
        sentiment_filter = None

    score_min, score_max = int(df_raw["Score"].min()), int(df_raw["Score"].max())
    score_range = st.slider("Score range", score_min, score_max, (score_min, score_max))
    sentence_search = st.text_input("🔍 Search in sentences", placeholder="e.g. passive income")

mask = (
    df_raw["Category"].isin(category_filter)
    & df_raw["Chapter"].isin(chapter_filter)
    & df_raw["Score"].between(score_range[0], score_range[1])
)
if has_sentiment and sentiment_filter is not None:
    mask &= df_raw["Sentiment"].isin(sentiment_filter)
if sentence_search.strip():
    mask &= df_raw["Sentence"].str.contains(
        re.escape(sentence_search.strip()), case=False, na=False
    )
filtered_df = df_raw[mask].copy()

source_label = (
    f"📄 {uploaded_file.name}" if uploaded_file else "Rich Dad Poor Dad"
)
st.markdown(f"""
<div class="hero">
  <p class="eyebrow">Financial Text Analyzer</p>
  <h1>Financial Insight<br>Dashboard</h1>
  <p>Analyzing <strong>{source_label}</strong> — rule-based classification &amp; sentiment scoring</p>
</div>
""", unsafe_allow_html=True)

kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)
with kpi1:
    st.metric("Total Matches", f"{len(df_raw):,}")
with kpi2:
    st.metric("Filtered Rows", f"{len(filtered_df):,}")
with kpi3:
    st.metric("Categories", str(df_raw["Category"].nunique()))
with kpi4:
    st.metric("Chapters", str(df_raw["Chapter"].nunique()))
with kpi5:
    st.metric("Avg Score", f"{df_raw['Score'].mean():.1f}")

st.markdown("---")

tab_labels = ["📊 Charts", "🗒️ Sentences", "📥 Export"]
if has_sentiment:
    tab_labels.insert(1, "💬 Sentiment")

tabs = st.tabs(tab_labels)
charts_tab    = tabs[0]
sentiment_tab = tabs[1] if has_sentiment else None
sentences_tab = tabs[2] if has_sentiment else tabs[1]
export_tab    = tabs[3] if has_sentiment else tabs[2]


with charts_tab:
    st.markdown('<p class="section-heading">Visual Breakdown</p>', unsafe_allow_html=True)
    st.markdown('<p class="section-caption">Interactive charts — hover for details, click legend to filter.</p>', unsafe_allow_html=True)

    if filtered_df.empty:
        st.info("No data matches the current filters.")
    else:
        row1_col1, row1_col2 = st.columns(2)

        with row1_col1:
            cat_scores = (
                filtered_df.groupby("Category")["Score"]
                .sum()
                .reset_index()
                .sort_values("Score", ascending=True)
            )
            fig_cat = px.bar(
                cat_scores,
                x="Score",
                y="Category",
                orientation="h",
                color="Category",
                color_discrete_sequence=CATEGORY_COLORS,
                title="Total Score by Category",
                labels={"Score": "Total Score", "Category": ""},
            )
            fig_cat.update_layout(
                showlegend=False,
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_family="Segoe UI",
                title_font_size=15,
            )
            st.plotly_chart(fig_cat, use_container_width=True)

        with row1_col2:
            cat_counts = filtered_df["Category"].value_counts().reset_index()
            cat_counts.columns = ["Category", "Count"]
            fig_donut = px.pie(
                cat_counts,
                names="Category",
                values="Count",
                hole=0.45,
                title="Distribution of Financial Categories",
                color_discrete_sequence=CATEGORY_COLORS,
            )
            fig_donut.update_traces(textposition="inside", textinfo="percent+label")
            fig_donut.update_layout(
                showlegend=True,
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_family="Segoe UI",
                title_font_size=15,
            )
            st.plotly_chart(fig_donut, use_container_width=True)

        row2_col1, row2_col2 = st.columns(2)

        with row2_col1:
            chap_scores = (
                filtered_df.groupby("Chapter")["Score"]
                .sum()
                .reset_index()
                .sort_values("Chapter")
            )
            chap_scores["Chapter Label"] = chap_scores["Chapter"].map(
                lambda c: CHAPTER_TITLES.get(int(c), f"Ch {c}")
            )
            fig_line = px.line(
                chap_scores,
                x="Chapter Label",
                y="Score",
                markers=True,
                title="Financial Insight Density per Chapter",
                labels={"Chapter Label": "Chapter", "Score": "Total Score"},
                color_discrete_sequence=["#176b52"],
            )
            fig_line.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_family="Segoe UI",
                title_font_size=15,
                xaxis_tickangle=-30,
            )
            st.plotly_chart(fig_line, use_container_width=True)

        with row2_col2:
            lesson_df = filtered_df[filtered_df["Category"] == "Financial Lesson Explanation"]
            if not lesson_df.empty:
                pattern_counts = lesson_df["Matched Pattern"].value_counts().reset_index()
                pattern_counts.columns = ["Pattern", "Count"]
                fig_patterns = px.bar(
                    pattern_counts,
                    x="Count",
                    y="Pattern",
                    orientation="h",
                    title="How Financial Lessons Are Explained",
                    labels={"Count": "Frequency", "Pattern": ""},
                    color_discrete_sequence=["#2a8569"],
                )
                fig_patterns.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_family="Segoe UI",
                    title_font_size=15,
                    showlegend=False,
                )
                st.plotly_chart(fig_patterns, use_container_width=True)
            else:
                st.info("No Financial Lesson Explanation matches for the current filter.")

        fig_hist = px.histogram(
            filtered_df,
            x="Score",
            nbins=10,
            title="Score Distribution",
            color_discrete_sequence=["#176b52"],
            labels={"Score": "Score", "count": "Frequency"},
        )
        fig_hist.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font_family="Segoe UI",
            title_font_size=15,
        )
        st.plotly_chart(fig_hist, use_container_width=True)


if has_sentiment and sentiment_tab is not None:
    with sentiment_tab:
        st.markdown('<p class="section-heading">Sentiment Analysis</p>', unsafe_allow_html=True)
        st.markdown(
            '<p class="section-caption">Lexicon-based tone classification: Positive, Neutral, Caution, or Negative.</p>',
            unsafe_allow_html=True,
        )

        if filtered_df.empty or "Sentiment" not in filtered_df.columns:
            st.info("No sentiment data available for the current filter.")
        else:
            sent_col1, sent_col2 = st.columns(2)

            with sent_col1:
                sent_counts = filtered_df["Sentiment"].value_counts().reset_index()
                sent_counts.columns = ["Sentiment", "Count"]
                fig_sent_pie = px.pie(
                    sent_counts,
                    names="Sentiment",
                    values="Count",
                    hole=0.4,
                    title="Sentiment Distribution",
                    color="Sentiment",
                    color_discrete_map=SENTIMENT_COLORS,
                )
                fig_sent_pie.update_traces(textposition="inside", textinfo="percent+label")
                fig_sent_pie.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_family="Segoe UI",
                    title_font_size=15,
                )
                st.plotly_chart(fig_sent_pie, use_container_width=True)

            with sent_col2:
                sent_by_cat = (
                    filtered_df.groupby(["Category", "Sentiment"])
                    .size()
                    .reset_index(name="Count")
                )
                fig_sent_bar = px.bar(
                    sent_by_cat,
                    x="Category",
                    y="Count",
                    color="Sentiment",
                    barmode="stack",
                    title="Sentiment Breakdown by Category",
                    color_discrete_map=SENTIMENT_COLORS,
                )
                fig_sent_bar.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_family="Segoe UI",
                    title_font_size=15,
                    xaxis_tickangle=-20,
                )
                st.plotly_chart(fig_sent_bar, use_container_width=True)

            sent_by_chap = (
                filtered_df.groupby(["Chapter", "Sentiment"])
                .size()
                .reset_index(name="Count")
            )
            sent_by_chap["Chapter Label"] = sent_by_chap["Chapter"].map(
                lambda c: CHAPTER_TITLES.get(int(c), f"Ch {c}")
            )
            fig_sent_chap = px.bar(
                sent_by_chap,
                x="Chapter Label",
                y="Count",
                color="Sentiment",
                barmode="group",
                title="Sentiment Tone per Chapter",
                color_discrete_map=SENTIMENT_COLORS,
                labels={"Chapter Label": "Chapter", "Count": "Count"},
            )
            fig_sent_chap.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_family="Segoe UI",
                title_font_size=15,
                xaxis_tickangle=-30,
            )
            st.plotly_chart(fig_sent_chap, use_container_width=True)

            fig_sentscore = px.histogram(
                filtered_df,
                x="Sentiment Score",
                color="Sentiment",
                nbins=30,
                barmode="overlay",
                title="Sentiment Score Distribution",
                color_discrete_map=SENTIMENT_COLORS,
                opacity=0.7,
            )
            fig_sentscore.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_family="Segoe UI",
                title_font_size=15,
            )
            st.plotly_chart(fig_sentscore, use_container_width=True)


with sentences_tab:
    st.markdown('<p class="section-heading">Extracted Sentences</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="section-caption">Financial and motivational passages matching your selected filters.</p>',
        unsafe_allow_html=True,
    )

    if filtered_df.empty:
        st.info("No sentences match these filters. Try selecting more categories or chapters.")
    else:
        table_col1, table_col2 = st.columns([2, 1])
        with table_col1:
            st.caption(f"Showing {len(filtered_df):,} matching records")
        with table_col2:
            sort_by = st.selectbox(
                "Sort results",
                ["Original order", "Highest score", "Chapter"],
                label_visibility="collapsed",
            )

        display_df = filtered_df.copy()
        if sort_by == "Highest score":
            display_df = display_df.sort_values(["Score", "Chapter"], ascending=[False, True])
        elif sort_by == "Chapter":
            display_df = display_df.sort_values(["Chapter", "Sentence No"])

        display_df.insert(
            2,
            "Chapter Name",
            display_df["Chapter"].map(lambda c: CHAPTER_TITLES.get(int(c), f"Chapter {c}")),
        )

        col_config = {
            "Chapter Name": st.column_config.TextColumn("Chapter Name"),
            "Sentence": st.column_config.TextColumn("Sentence", width="large"),
            "Score": st.column_config.NumberColumn("Score", format="%d"),
        }
        if has_sentiment and "Sentiment" in display_df.columns:
            col_config["Sentiment"] = st.column_config.TextColumn("Sentiment")
            col_config["Sentiment Score"] = st.column_config.NumberColumn(
                "Sentiment Score", format="%.2f"
            )

        st.dataframe(
            display_df,
            use_container_width=True,
            height=520,
            hide_index=True,
            column_config=col_config,
        )


with export_tab:
    st.markdown('<p class="section-heading">Take the Data With You</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="section-caption">Download a clean CSV containing the records shown in your current view.</p>',
        unsafe_allow_html=True,
    )

    export_col, details_col = st.columns(2)
    with export_col:
        st.markdown("#### Your export")
        st.metric("Records included", f"{len(filtered_df):,}")
        st.caption("Includes the selected categories, chapters, score range, and sentence search.")
        st.download_button(
            label="⬇️ Download filtered results (CSV)",
            data=filtered_df.to_csv(index=False),
            file_name="financial_text_analysis_filtered.csv",
            mime="text/csv",
            disabled=filtered_df.empty,
            use_container_width=True,
        )
    with details_col:
        st.markdown("#### Current selection")
        st.write(f"**Categories:** {len(category_filter)} selected")
        st.write(f"**Chapters:** {len(chapter_filter)} selected")
        st.write(f"**Score range:** {score_range[0]} – {score_range[1]}")
        if sentence_search.strip():
            st.write(f"**Search phrase:** '{sentence_search.strip()}'")
        else:
            st.write("**Search phrase:** None")

    if filtered_df.empty:
        st.info("There are no matching records to export. Update the filters to prepare a CSV.")
    else:
        with st.expander("Preview the CSV data"):
            st.dataframe(filtered_df.head(10), use_container_width=True, hide_index=True)
