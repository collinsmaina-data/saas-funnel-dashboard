"""
SaaS Funnel Dashboard
Run: streamlit run dashboard.py
Needs saas_funnel_data.csv in the same folder.
"""

import os

import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# Set the page title and use the full browser width
st.set_page_config(page_title="SaaS Funnel Dashboard", layout="wide")


# Load the CSV and cache it so filter changes don't re-read the file
@st.cache_data
def load_data(path, modified):
    # Read the raw file
    df = pd.read_csv(path)

    # Convert every date column to datetime (blanks become NaT)
    date_cols = ["created_date", "mql_date", "demo_booked_date",
                 "demo_completed_date", "trial_start_date", "closed_date"]
    for c in date_cols:
        df[c] = pd.to_datetime(df[c], errors="coerce")

    # Flag won deals: "Closed Won" plus "Churned" (churned customers did close first)
    df["won"] = df["current_stage"].isin(["Closed Won", "Churned"])

    # Add a month column for the trend chart
    df["created_month"] = df["created_date"].dt.to_period("M").dt.to_timestamp()
    return df


# Pass the file's last-modified time so a new CSV automatically refreshes the cache
CSV_PATH = "saas_funnel_data.csv"
df = load_data(CSV_PATH, os.path.getmtime(CSV_PATH))

# ── Sidebar filters ──
st.sidebar.header("Filters")

# Date range filter on the lead creation date
min_d, max_d = df["created_date"].min().date(), df["created_date"].max().date()
date_range = st.sidebar.date_input("Created between", (min_d, max_d),
                                   min_value=min_d, max_value=max_d)

# Multi-select filters for source, company size and sales rep (all selected by default)
sources = st.sidebar.multiselect("Lead source", sorted(df["lead_source"].unique()),
                                 default=sorted(df["lead_source"].unique()))
sizes = st.sidebar.multiselect("Company size", sorted(df["company_size"].unique()),
                               default=sorted(df["company_size"].unique()))
reps = st.sidebar.multiselect("Sales rep", sorted(df["sales_rep"].unique()),
                              default=sorted(df["sales_rep"].unique()))

# Apply the filters (date_input returns one date while the user is mid-selection)
if len(date_range) == 2:
    start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
else:
    start, end = pd.Timestamp(min_d), pd.Timestamp(max_d)

f = df[
    df["created_date"].between(start, end)
    & df["lead_source"].isin(sources)
    & df["company_size"].isin(sizes)
    & df["sales_rep"].isin(reps)
]

# Stop early if the filters leave nothing to show
if f.empty:
    st.warning("No leads match these filters.")
    st.stop()

# ── Title ──
st.title("SaaS Sales Funnel Dashboard")

# ── KPI cards ──
# Compute headline numbers from the filtered data
total_leads = len(f)
won = int(f["won"].sum())
revenue = f.loc[f["won"], "deal_value"].sum()
avg_deal = f.loc[f["won"], "deal_value"].mean() if won else 0
churned = int((f["current_stage"] == "Churned").sum())

# Show them in a row of five metric cards
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total leads", f"{total_leads:,}")
k2.metric("Deals won", f"{won:,}")
k3.metric("Lead → Won", f"{won / total_leads * 100:.1f}%")
k4.metric("Revenue", f"${revenue:,.0f}")
k5.metric("Avg deal size", f"${avg_deal:,.0f}")

st.divider()

# ── Funnel ──
# Count how many leads reached each stage (based on the date
