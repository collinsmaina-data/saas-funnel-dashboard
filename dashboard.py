"""
SaaS Funnel Dashboard
Run: streamlit run dashboard.py
Needs saas_funnel_data.csv in the same folder.
"""

import io
import os

import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# Set the page title and use the full browser width
st.set_page_config(page_title="SaaS Funnel Dashboard", layout="wide")

# The columns the dashboard needs, and the stage names it understands
REQUIRED = ["lead_id", "created_date", "lead_source", "company_size", "sales_rep",
            "current_stage", "mql_date", "demo_booked_date", "days_mql_to_demo_booked",
            "demo_completed_date", "trial_start_date", "closed_date", "deal_value"]
EXPECTED_STAGES = ["Lead", "MQL", "Demo Booked", "Demo Completed",
                   "Closed Won", "Closed Lost", "Churned"]


# Read the CSV (from a file path or from uploaded bytes) and cache the result
@st.cache_data
def read_csv(source, modified):
    if isinstance(source, bytes):
        return pd.read_csv(io.BytesIO(source))
    return pd.read_csv(source)


# Clean the raw table: dates, the "won" flag and a month column
def prepare(raw):
    df = raw.copy()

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


# ── Data source ──
# Let the user upload a new CSV; otherwise use the default file
CSV_PATH = "saas_funnel_data.csv"
st.sidebar.header("Data")
uploaded = st.sidebar.file_uploader("Upload a new CSV (optional)", type="csv")

if uploaded is not None:
    raw = read_csv(uploaded.getvalue(), 0)
    st.sidebar.caption("Using your uploaded file.")
else:
    # Pass the file's last-modified time so a replaced CSV refreshes the cache
    raw = read_csv(CSV_PATH, os.path.getmtime(CSV_PATH))
    st.sidebar.caption(f"Using {CSV_PATH}.")

# Stop with a clear message if the file is missing columns the dashboard needs
missing = [c for c in REQUIRED if c not in raw.columns]
if missing:
    st.error("This file is missing required columns: " + ", ".join(missing))
    st.stop()

df = prepare(raw)

# Stop if the creation dates could not be read at all
if df["created_date"].notna().sum() == 0:
    st.error("The created_date column could not be read as dates (use YYYY-MM-DD).")
    st.stop()

# Warn if the file has stage names the dashboard does not recognise
unexpected = sorted(set(df["current_stage"].dropna().unique()) - set(EXPECTED_STAGES))
if unexpected:
    st.warning("Unrecognised values in current_stage: " + ", ".join(unexpected)
               + ". Expected: " + ", ".join(EXPECTED_STAGES)
               + ". Deals with other labels may be miscounted.")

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
# Count how many leads reached each stage (based on the date columns)
stage_counts = pd.DataFrame({
    "stage": ["Leads", "MQL", "Demo Booked", "Demo Completed", "Trial", "Won"],
    "count": [
        total_leads,
        f["mql_date"].notna().sum(),
        f["demo_booked_date"].notna().sum(),
        f["demo_completed_date"].notna().sum(),
        f["trial_start_date"].notna().sum(),
        won,
    ],
})

# Step conversion = this stage divided by the previous stage
stage_counts["step_conv_%"] = (
    stage_counts["count"] / stage_counts["count"].shift(1) * 100
).round(1)

# ── Key findings ──
# Work out the win rate and lead volume for each source
src = f.groupby("lead_source").agg(leads=("lead_id", "count"), won=("won", "sum"))
src["rate"] = src["won"] / src["leads"] * 100

# Pick the best converting source and the biggest source by volume
best_src = src["rate"].idxmax()
top_src = src["leads"].idxmax()

# Find the funnel step with the lowest conversion rate
steps = stage_counts.dropna(subset=["step_conv_%"])
worst = steps.loc[steps["step_conv_%"].idxmin()]
prev_stage = stage_counts.loc[worst.name - 1, "stage"]

# Write the findings as three bullet points (they update with the filters)
st.subheader("Key findings")
st.markdown(
    f"- **{best_src}** converts best: {src.loc[best_src, 'rate']:.1f}% of its leads become customers.\n"
    f"- **{top_src}** brings the most leads ({src.loc[top_src, 'leads']:,}) "
    f"and converts at {src.loc[top_src, 'rate']:.1f}%.\n"
    f"- The weakest funnel step is **{prev_stage} → {worst['stage']}**: "
    f"only {worst['step_conv_%']:.1f}% move on."
)
st.divider()

# Draw the funnel chart and show the step conversion table beside it
left, right = st.columns([3, 2])

with left:
    st.subheader("Funnel")
    fig_funnel = go.Figure(go.Funnel(
        y=stage_counts["stage"],
        x=stage_counts["count"],
        textinfo="value+percent previous",
    ))
    fig_funnel.update_layout(margin=dict(l=0, r=0, t=10, b=10), height=420)
    st.plotly_chart(fig_funnel, width="stretch")

with right:
    st.subheader("Step conversion")
    display = stage_counts.copy()
    display["step_conv_%"] = display["step_conv_%"].map(
        lambda v: "-" if pd.isna(v) else f"{v:.1f}")
    st.dataframe(display, hide_index=True, width="stretch")
    st.caption("Won includes customers who later churned "
               f"({churned} in this selection).")

st.divider()

# ── Lead source performance ──
st.subheader("Lead source performance")

# Build one row per source: leads, wins, win rate and revenue
by_source = (
    f.groupby("lead_source")
    .agg(leads=("lead_id", "count"),
         won=("won", "sum"),
         revenue=("deal_value", "sum"))
    .reset_index()
)
by_source["win_rate_%"] = (by_source["won"] / by_source["leads"] * 100).round(1)
by_source = by_source.sort_values("leads", ascending=False)

# Show lead volume, win rate and revenue side by side
c1, c2, c3 = st.columns(3)

with c1:
    fig = px.bar(by_source, x="lead_source", y="leads", title="Leads by source")
    fig.update_layout(xaxis_title=None, height=350)
    st.plotly_chart(fig, width="stretch")

with c2:
    fig = px.bar(by_source.sort_values("win_rate_%", ascending=False),
                 x="lead_source", y="win_rate_%", title="Lead → Won rate (%)")
    fig.update_layout(xaxis_title=None, height=350)
    st.plotly_chart(fig, width="stretch")

with c3:
    fig = px.bar(by_source.sort_values("revenue", ascending=False),
                 x="lead_source", y="revenue", title="Revenue by source ($)")
    fig.update_layout(xaxis_title=None, height=350)
    st.plotly_chart(fig, width="stretch")

st.divider()

# ── Company size and sales rep ──
c4, c5 = st.columns(2)

# Win rate and average deal size by company size
with c4:
    st.subheader("By company size")
    by_size = (
        f.groupby("company_size")
        .agg(leads=("lead_id", "count"), won=("won", "sum"),
             avg_deal=("deal_value", lambda s: s[s > 0].mean()))
        .reset_index()
    )
    by_size["win_rate_%"] = (by_size["won"] / by_size["leads"] * 100).round(1)
    fig = px.bar(by_size, x="company_size", y="win_rate_%",
                 hover_data=["leads", "won", "avg_deal"],
                 title="Lead → Won rate (%) by company size")
    fig.update_layout(xaxis_title=None, height=350)
    st.plotly_chart(fig, width="stretch")

# Revenue and win rate for each sales rep
with c5:
    st.subheader("By sales rep")
    by_rep = (
        f.groupby("sales_rep")
        .agg(leads=("lead_id", "count"), won=("won", "sum"),
             revenue=("deal_value", "sum"))
        .reset_index()
    )
    by_rep["win_rate_%"] = (by_rep["won"] / by_rep["leads"] * 100).round(1)
    fig = px.bar(by_rep.sort_values("revenue", ascending=False),
                 x="sales_rep", y="revenue", hover_data=["leads", "won", "win_rate_%"],
                 title="Revenue by sales rep ($)")
    fig.update_layout(xaxis_title=None, height=350)
    st.plotly_chart(fig, width="stretch")

st.divider()

# ── Trend and speed to demo ──
c6, c7 = st.columns(2)

# Leads created and deals won per month
with c6:
    st.subheader("Monthly trend")
    monthly = (
        f.groupby("created_month")
        .agg(leads=("lead_id", "count"), won=("won", "sum"))
        .reset_index()
    )
    fig = px.line(monthly, x="created_month", y=["leads", "won"], markers=True,
                  title="Leads created vs deals won (by creation month)")
    fig.update_layout(xaxis_title=None, yaxis_title=None, height=350)
    st.plotly_chart(fig, width="stretch")

# Distribution of days between MQL and demo booking
with c7:
    st.subheader("Speed to demo")
    speed = f["days_mql_to_demo_booked"].dropna()
    fig = px.histogram(speed, nbins=15, title="Days from MQL to demo booking")
    fig.update_layout(xaxis_title="Days", yaxis_title="Leads",
                      showlegend=False, height=350)
    st.plotly_chart(fig, width="stretch")
    st.caption(f"Median: {speed.median():.0f} days | Mean: {speed.mean():.1f} days")

# ── Raw data ──
# Let the user inspect the filtered rows
with st.expander("View filtered data"):
    st.dataframe(f.drop(columns=["created_month"]), width="stretch")
