# AirLoop Broadband – Business KPI Dashboard

Interactive customer churn, retention and revenue-risk dashboard built with Streamlit, pandas and Plotly.

## Reporting period
1 November 2025 to 31 October 2026. Data date: 31 October 2026.

## KPIs
- **Customers in file:** customers active at any time during the reporting window.
- **Churn rate:** customers who cancelled during the window / customers in the file.
- **Retention rate:** customers still active on 31 October 2026 / customers in the file.
- **Monthly revenue lost:** sum of monthly charges for customers who churned during the window.
- **Revenue at risk:** monthly charges of active month-to-month customers with 2 or more support tickets in the last 90 days.
- **Tenure:** mean tenure months shown separately for active and churned customers.

## Filters
Contract, tenure band (0–6, 7–12, 13–24, 25–48, 49+ months), and payment method.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

The customer-level KPIs and charts recalculate when filters change. The supplied monthly snapshot contains only company-wide totals and no customer segment fields, so the company-wide MRR trend is shown separately as unfiltered context.
