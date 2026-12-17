import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="AirLoop | Business KPI Dashboard",
    page_icon="📊",
    layout="wide"
)

START_DATE = pd.Timestamp("2025-11-01")
END_DATE = pd.Timestamp("2026-10-31")

@st.cache_data
def load_data():
    customers = pd.read_csv("data/airloop_customers_clean.csv")
    monthly = pd.read_csv("data/monthly_snapshot.csv")
    customers["signup_date"] = pd.to_datetime(customers["signup_date"], errors="coerce")
    customers["churn_date"] = pd.to_datetime(customers["churn_date"], errors="coerce")
    customers["tenure_band"] = pd.cut(
        customers["tenure_months"],
        bins=[-1, 6, 12, 24, 48, float("inf")],
        labels=["0–6", "7–12", "13–24", "25–48", "49+"]
    )
    return customers, monthly

df, monthly = load_data()

st.title("📊 AirLoop Broadband | Business KPI Dashboard")
st.caption("Customer churn, retention and revenue risk | Reporting window: 1 Nov 2025 – 31 Oct 2026 | Data up to 31 Oct 2026")

# Keep only customers active at some point in the reporting window.
cohort = df[
    (df["signup_date"] <= END_DATE) &
    (df["churn_date"].isna() | (df["churn_date"] >= START_DATE))
].copy()

st.sidebar.header("Dashboard filters")
contract_options = ["All"] + sorted(cohort["contract"].dropna().unique().tolist())
tenure_options = ["All"] + ["0–6", "7–12", "13–24", "25–48", "49+"]
payment_options = ["All"] + sorted(cohort["payment_method"].dropna().unique().tolist())

selected_contract = st.sidebar.selectbox("Contract", contract_options)
selected_tenure = st.sidebar.selectbox("Tenure band (months)", tenure_options)
selected_payment = st.sidebar.selectbox("Payment method", payment_options)

filtered = cohort.copy()
if selected_contract != "All":
    filtered = filtered[filtered["contract"] == selected_contract]
if selected_tenure != "All":
    filtered = filtered[filtered["tenure_band"].astype(str) == selected_tenure]
if selected_payment != "All":
    filtered = filtered[filtered["payment_method"] == selected_payment]

# Reporting-window churn and end-date active customers.
churned = filtered[filtered["churn_date"].between(START_DATE, END_DATE)]
active = filtered[
    filtered["churn_date"].isna() | (filtered["churn_date"] > END_DATE)
]

total_count = len(filtered)
churn_count = len(churned)
active_count = len(active)
churn_rate = (churn_count / total_count * 100) if total_count else 0
retention_rate = (active_count / total_count * 100) if total_count else 0
revenue_lost = churned["monthly_charges"].sum()
risk_customers = active[
    (active["contract"] == "Month-to-month") &
    (active["support_tickets_90d"] >= 2)
]
revenue_at_risk = risk_customers["monthly_charges"].sum()
active_tenure = active["tenure_months"].mean() if active_count else 0
churned_tenure = churned["tenure_months"].mean() if churn_count else 0

st.subheader("Key performance indicators")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Churn rate", f"{churn_rate:.1f}%", f"{churn_count:,} churned")
k2.metric("Retention rate", f"{retention_rate:.1f}%", f"{active_count:,} retained")
k3.metric("Monthly revenue lost", f"₹{revenue_lost:,.0f}")
k4.metric("Revenue at risk", f"₹{revenue_at_risk:,.0f}", f"{len(risk_customers):,} at-risk customers")

k5, k6, k7 = st.columns(3)
k5.metric("Customers in selected segment", f"{total_count:,}")
k6.metric("Average tenure – active", f"{active_tenure:.1f} months")
k7.metric("Average tenure – churned", f"{churned_tenure:.1f} months")

st.divider()
st.subheader("Customer segment analysis")

if filtered.empty:
    st.warning("No customers match the selected filters. Change one or more filters.")
else:
    left, right = st.columns(2)

    # Churn rate by contract, recalculated inside each segment.
    contract_chart = filtered.groupby("contract", observed=False).apply(
        lambda g: pd.Series({
            "Churn rate (%)": (
                g["churn_date"].between(START_DATE, END_DATE).sum() / len(g) * 100
            ) if len(g) else 0
        }),
        include_groups=False
    ).reset_index()
    with left:
        fig = px.bar(
            contract_chart, x="contract", y="Churn rate (%)",
            title="Which contract group has the highest churn?",
            color_discrete_sequence=["#2563EB"], text_auto=".1f"
        )
        fig.update_yaxes(title="Churn rate (%)", rangemode="tozero")
        fig.update_xaxes(title="Contract type")
        st.plotly_chart(fig, use_container_width=True)

    tenure_chart = filtered.groupby("tenure_band", observed=False).apply(
        lambda g: pd.Series({
            "Churn rate (%)": (
                g["churn_date"].between(START_DATE, END_DATE).sum() / len(g) * 100
            ) if len(g) else 0
        }),
        include_groups=False
    ).reset_index()
    with right:
        fig = px.bar(
            tenure_chart, x="tenure_band", y="Churn rate (%)",
            title="How does churn vary by customer tenure?",
            color_discrete_sequence=["#0F766E"], text_auto=".1f"
        )
        fig.update_yaxes(title="Churn rate (%)", rangemode="tozero")
        fig.update_xaxes(title="Tenure (months)")
        st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2)
    payment_chart = filtered.groupby("payment_method", observed=False).apply(
        lambda g: pd.Series({
            "Churn rate (%)": (
                g["churn_date"].between(START_DATE, END_DATE).sum() / len(g) * 100
            ) if len(g) else 0
        }),
        include_groups=False
    ).reset_index().sort_values("Churn rate (%)", ascending=False)
    with left:
        fig = px.bar(
            payment_chart, x="payment_method", y="Churn rate (%)",
            title="Which payment method has higher churn?",
            color_discrete_sequence=["#7C3AED"], text_auto=".1f"
        )
        fig.update_yaxes(title="Churn rate (%)", rangemode="tozero")
        fig.update_xaxes(title="Payment method", tickangle=-25)
        st.plotly_chart(fig, use_container_width=True)

    # Monthly churn trend is recalculated from the selected customer records.
    trend_rows = []
    for month in pd.date_range("2025-11-01", "2026-10-01", freq="MS"):
        next_month = month + pd.offsets.MonthBegin(1)
        active_at_start = filtered[
            (filtered["signup_date"] < month) &
            (filtered["churn_date"].isna() | (filtered["churn_date"] >= month))
        ]
        left_in_month = filtered[
            (filtered["churn_date"] >= month) &
            (filtered["churn_date"] < next_month)
        ]
        rate = (len(left_in_month) / len(active_at_start) * 100) if len(active_at_start) else 0
        trend_rows.append({
            "Month": month.strftime("%b %Y"),
            "Churned customers": len(left_in_month),
            "Churn rate (%)": rate
        })
    trend = pd.DataFrame(trend_rows)
    with right:
        fig = px.line(
            trend, x="Month", y="Churn rate (%)",
            title="How has monthly churn changed?",
            markers=True, color_discrete_sequence=["#D97706"]
        )
        fig.update_yaxes(title="Monthly churn rate (%)", rangemode="tozero")
        fig.update_xaxes(title="Month")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Revenue risk by plan")
    if not active.empty:
        plan_risk = active[
            (active["contract"] == "Month-to-month") &
            (active["support_tickets_90d"] >= 2)
        ].groupby("plan", as_index=False)["monthly_charges"].sum()
        plan_risk = plan_risk.rename(columns={"monthly_charges": "Revenue at risk (₹)"})
        if not plan_risk.empty:
            fig = px.bar(
                plan_risk, x="plan", y="Revenue at risk (₹)",
                title="Which plans contribute most to revenue at risk?",
                color_discrete_sequence=["#B45309"], text_auto=",.0f"
            )
            fig.update_yaxes(title="Monthly revenue at risk (₹)", rangemode="tozero")
            fig.update_xaxes(title="Plan")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No at-risk customers in the selected segment.")

    st.subheader("How to read this dashboard")
    st.write(
        "Use the sidebar filters to focus on a contract type, tenure band and payment method. "
        "The KPI cards and customer-level charts recalculate for the selected segment. "
        "Churn rate is customers who cancelled during 1 Nov 2025–31 Oct 2026 divided by "
        "customers active at any time in that reporting window. Retention rate is customers "
        "still active on 31 Oct 2026 divided by the same reporting-window customer group. "
        "Revenue at risk is the sum of monthly charges for active month-to-month customers "
        "with 2 or more support tickets in the last 90 days."
    )

st.caption("Practice dataset supplied by EdVyro. All business names and customer records are fictional.")
