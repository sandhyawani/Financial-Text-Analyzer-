import os
import re

import pandas as pd
import plotly.express as px
import streamlit as st

from data_validation import load_analysis_csv

# =========================
# PAGE CONFIG
# =========================
st.set_page_config(
    page_title="Financial Advice Intelligence System",
    page_icon="💡",
    layout="wide"
)

# =========================
# PATHS
# =========================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "output", "csv", "rich_dad_analysis_output.csv")

# =========================
# HEADER
# =========================
st.markdown(
    """
    <h1 style="text-align:center;">💡 Financial Advice Intelligence System</h1>
    <p style="text-align:center; color:gray;">
        Real-World Decision Support for Financial Advice<br>
        <b>Source:</b> Rich Dad Poor Dad – Robert Kiyosaki
    </p>
    <hr>
    """,
    unsafe_allow_html=True
)

# =========================
# LOAD DATA
# =========================
if not os.path.exists(CSV_PATH):
    st.error("❌ Analysis CSV not found. Run backend first.")
    st.stop()

df = pd.read_csv(CSV_PATH)

# =========================
# SIDEBAR FILTERS
# =========================
st.sidebar.header("🔍 Filters")

category_filter = st.sidebar.multiselect(
    "Category",
    options=df["Category"].unique(),
    default=df["Category"].unique()
)

action_filter = st.sidebar.multiselect(
    "Actionability",
    options=df["Actionability"].unique(),
    default=df["Actionability"].unique()
)

risk_filter = st.sidebar.multiselect(
    "Risk Level",
    options=df["Risk Level"].unique(),
    default=df["Risk Level"].unique()
)

filtered_df = df[
    (df["Category"].isin(category_filter)) &
    (df["Actionability"].isin(action_filter)) &
    (df["Risk Level"].isin(risk_filter))
]

# =========================
# KPI METRICS
# =========================
st.subheader("📊 Key Decision Metrics")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Advice", len(filtered_df))
c2.metric(
    "Actionable Advice",
    int((filtered_df["Actionability"] == "Actionable Advice").sum())
)
c3.metric(
    "High Risk Advice",
    int((filtered_df["Risk Level"] == "High Risk").sum())
)
c4.metric(
    "Misleading Flags",
    int((filtered_df["Hype Flag"] == "Potentially Misleading").sum())
)

st.markdown("---")

# =========================
# 🔥 TOP PRACTICAL ADVICE
# =========================
st.subheader("🔥 Top Practical Advice (What You Can Actually Do)")

top_practical = filtered_df[
    filtered_df["Actionability"] == "Actionable Advice"
].sort_values("Practical Strength", ascending=False).head(10)

if top_practical.empty:
    st.info("No actionable advice found with current filters.")
else:
    st.dataframe(
        top_practical[[
            "Sentence",
            "Category",
            "Practical Strength",
            "Risk Level"
        ]],
        use_container_width=True,
        height=320
    )

# =========================
# TWO-COLUMN LAYOUT
# =========================
left, right = st.columns(2)

# =========================
# ⚠️ HIGH RISK ADVICE
# =========================
with left:
    st.subheader("⚠️ High-Risk Advice (Read Carefully)")

    high_risk = filtered_df[
        filtered_df["Risk Level"] == "High Risk"
    ]

    if high_risk.empty:
        st.success("No high-risk advice detected 🎉")
    else:
        st.dataframe(
            high_risk[[
                "Sentence",
                "Category",
                "Practical Strength"
            ]],
            use_container_width=True,
            height=300
        )

# =========================
# 🚩 MISLEADING / HYPE
# =========================
with right:
    st.subheader("🚩 Potentially Misleading / Hype Advice")

    misleading = filtered_df[
        filtered_df["Hype Flag"] == "Potentially Misleading"
    ]

    if misleading.empty:
        st.success("No misleading advice detected ✅")
    else:
        st.dataframe(
            misleading[[
                "Sentence",
                "Sentiment",
                "Actionability"
            ]],
            use_container_width=True,
            height=300
        )

st.markdown("---")

# =========================
# 📄 FULL DATA
# =========================
with st.expander("📄 View Full Filtered Dataset"):
    st.dataframe(filtered_df, use_container_width=True)

# =========================
# ⬇️ DOWNLOAD
# =========================
st.download_button(
    "⬇️ Download Filtered CSV",
    filtered_df.to_csv(index=False),
    file_name="financial_advice_filtered.csv",
    mime="text/csv"
)
