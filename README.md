# SaaS Sales Funnel Dashboard

An interactive dashboard that shows where leads drop off in a B2B SaaS sales funnel, which lead sources actually convert, and how revenue splits by company size and sales rep.

**Live demo:** [saas-funnel-dashboard.streamlit.app](https://saas-funnel-dashboard.streamlit.app)

![Dashboard screenshot](screenshot.png)

## The problem

Imagine a sales team where someone spends Monday morning every week exporting CRM data, counting how many leads reached each stage, working out which sources convert best, and building charts by hand. It is slow, repetitive and easy to get wrong.

## The solution

This dashboard does that work automatically. Replace the CSV with the latest export and the funnel, conversion rates, revenue and source comparisons all recalculate, with no code changes. Filters for date range, lead source, company size and sales rep let the team answer follow-up questions without rebuilding anything.

An optional script, `weekly_report.py`, writes a short summary of the last 7 days so nobody even needs to open the dashboard.

## What the data shows

Dataset: 4,200 leads created April 2025 to March 2026.

- **Overall:** 133 deals won (3.2% of leads), $3.9M revenue, $29K average deal.
- **Referral converts best:** 16.7% of referral leads become customers, and referrals produce about half of all wins.
- **Paid Ads is the biggest source but converts worst:** 1,498 leads (36% of the total) produced only 9 wins, a 0.6% win rate.
- **Weakest funnel step:** Trial to Won, at 30%.
- **Other big drop-offs:** only 55.6% of MQLs book a demo, and only 43.8% of completed demos start a trial.
- "Won" includes 23 customers who later churned, since they closed before churning.

## Dashboard features

- Filters: date range, lead source, company size, sales rep
- KPI cards: leads, deals won, lead-to-won rate, revenue, average deal size
- Auto-generated key findings that update with the filters
- Funnel chart with step-to-step conversion
- Win rate and revenue by lead source, company size and sales rep
- Monthly trend and speed from MQL to demo booking

## How to run

```
pip install -r requirements.txt
python3 -m streamlit run dashboard.py
```

Keep `saas_funnel_data.csv` in the same folder as `dashboard.py`.

## Updating the data

1. Save the new export as `saas_funnel_data.csv` in the same folder as `dashboard.py` (overwrite the old file).
2. Click **Rerun** in the browser. The dashboard detects the changed file and reloads it.

The new file works as long as it keeps the same format:

- **Columns:** `lead_id`, `created_date`, `mql_date`, `demo_booked_date`, `demo_completed_date`, `trial_start_date`, `closed_date`, `current_stage`, `lead_source`, `company_size`, `sales_rep`, `deal_value`, `days_mql_to_demo_booked`
- **Stages:** `current_stage` uses "Closed Won", "Closed Lost" and "Churned"
- **Dates:** a format pandas can read (for example `2026-04-15`); blank means the lead never reached that stage

For an export from a different CRM, rename its columns and stage labels to match with a small `df.rename(...)` step right after the CSV is loaded. New sources, reps, company sizes and date ranges are picked up automatically.

## Automating the weekly report

`weekly_report.py` summarises the latest 7 days (leads, MQLs, demos booked, trials, wins and top source) and saves it to `weekly_summary.txt`.

```
python3 weekly_report.py
```

Next steps to remove the rest of the manual work:
1. Pull the data straight from the CRM instead of exporting a CSV
2. Schedule the script every Monday with cron or GitHub Actions
3. Send the summary by email or Slack

## Method notes

- A lead counts as having reached a stage if that stage's date is filled in.
- Step conversion is each stage divided by the previous stage.
- Win rate is won deals divided by total leads for that group.
- Recent leads have had less time to progress, so the latest weeks understate trial and win counts.

## Tools

Python, pandas, Streamlit, Plotly
