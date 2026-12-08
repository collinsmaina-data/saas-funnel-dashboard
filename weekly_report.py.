import pandas as pd

# Read the latest export of the CRM data
df = pd.read_csv("saas_funnel_data.csv", parse_dates=["created_date", "closed_date"])

# Mark a deal as won if it is Closed Won or Churned
df["won"] = df["current_stage"].isin(["Closed Won", "Churned"])

# Use the newest date in the data as "today" and look at the last 7 days
end = df["created_date"].max()
week = df[df["created_date"] > end - pd.Timedelta(days=7)]

# Count how many of this week's leads reached each stage
stages = {
    "Leads": len(week),
    "MQL": week["mql_date"].notna().sum(),
    "Demo booked": week["demo_booked_date"].notna().sum(),
    "Trial": week["trial_start_date"].notna().sum(),
    "Won": week["won"].sum(),
}

# Find the lead source that brought the most leads this week
top_source = week["lead_source"].value_counts().idxmax()

# Write the summary as plain text
lines = [f"Weekly funnel report (week ending {end:%d %b %Y})"]
lines += [f"- {name}: {n}" for name, n in stages.items()]
lines.append(f"- Top source this week: {top_source}")
report = "\n".join(lines)

# Save it to a file (this is where you would email it or post it to Slack)
with open("weekly_summary.txt", "w") as f:
    f.write(report)
print(report)
