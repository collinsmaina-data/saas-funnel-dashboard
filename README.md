# SaaS Sales Funnel Dashboard

An interactive dashboard that shows where leads drop off in a B2B SaaS sales funnel, which lead sources actually convert, and how revenue splits by company size and sales rep.

**Live demo:** [saas-funnel-dashboard.streamlit.app](https://saas-funnel-dashboard.streamlit.app)

![Dashboard screenshot](screenshot.png)

## The problem

Imagine a sales team where someone spends Monday morning every week exporting CRM data, counting how many leads reached each stage, working out which sources convert best, and building charts by hand. It is slow, repetitive and easy to get wrong.

## The solution

This dashboard does that work automatically. Upload the latest CSV export and the funnel, conversion rates, revenue and source comparisons all recalculate, with no code changes. Filters for date range, lead source, company size and sales rep let the team answer follow-up questions without rebuilding anything.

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

- **Upload button:** drop in a new CSV and the whole dashboard updates
- **Built-in checks:** clear messages for missing columns, unreadable dates and unrecognised stage names, instead of quietly wrong numbers
- Filters: date range, lead source, company size, sales rep
- KPI cards: leads, deals won, lead-to-won rate, revenue, average deal size
- Auto-generated key findings that update with the filters
- Funnel chart with step-to-step conversion
- Win rate and revenue by lead source, company size and sales rep
- Monthly trend and speed from MQL to demo booking

## Try the upload yourself

1. Download `saas_funnel_data_q2_2026.csv` from this repo. It is a second, synthetic export in the same format (1,300 leads, April to June 2026, with one new lead source, Webinar).
2. Open the [live demo](https://saas-funnel-dashboard.streamlit.app).
3. In the sidebar, click **Browse files** under "Upload a new CSV" and choose the file.
4. The dashboard switches to 1,300 leads and the new date range. Click the x next to the file name to go back to the original data.

Uploads only last for your own browser session and are not saved. Please don't upload confidential data to the public demo.

## Testing

I tested the dashboard with the second export above and it updated with no code changes. I also tried messy files:

| File problem | What the dashboard does |
|---|---|
| A column is renamed | Stops with a message naming the missing column |
| A stage is labelled "Closed-Won" instead of "Closed Won" | Shows a warning with the unrecognised label |
| Dates can't be read | Stops with a message asking for YYYY-MM-DD |

## How to run locally

```
pip install -r requirements.txt
python3 -m streamlit run dashboard.py
```

Keep `saas_funnel_data.csv` in the same folder as `dashboard.py`. You can also replace that file with a new export and click **Rerun**.

## What the CSV needs

- **Columns:** `lead_id`, `created_date`, `mql_date`, `demo_booked_date`, `demo_completed_date`, `trial_start_date`, `closed_date`, `current_stage`, `lead_source`, `company_size`, `sales_rep`, `deal_value`, `days_mql_to_demo_booked`
- **Stages:** `current_stage` uses "Lead", "MQL", "Demo Booked", "Demo Completed", "Closed Won", "Closed Lost" and "Churned"
- **Dates:** YYYY-MM-DD; blank means the lead never reached that stage

For an export from a different CRM, rename its columns and stage labels to match. New sources, reps, company sizes and date ranges are picked up automatically.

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
