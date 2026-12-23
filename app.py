
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Zippto Night Owl Dashboard",
    page_icon="🌙",
    layout="wide"
)

st.title("🌙 Zippto Night Owl Dashboard")
st.subheader("Late-night Orders: Performance & Profitability")


def load_data():
    df = pd.read_csv("zippto_dashboard_data.zip", compression="zip")

    df["order_date"] = pd.to_datetime(df["order_date"])
    df["week"] = df["order_date"].dt.to_period("W").astype(str)

    df["hour_band"] = pd.cut(
        df["hour_ist"],
        bins=[-1, 4, 10, 16, 23],
        labels=["Night", "Morning", "Afternoon", "Evening"]
    )

    return df

df = load_data()

exp = pd.read_csv("experiment_assignment.csv")

exp = exp[["customer_id", "experiment_group"]].drop_duplicates(
    subset="customer_id"
)

df = df.merge(
    exp,
    on="customer_id",
    how="left"
)

df["experiment_group"] = df["experiment_group"].fillna("Not assigned")

# SIDEBAR FILTERS
st.sidebar.header("Filters")

# City Filter
cities = st.sidebar.multiselect(
    "Select City",
    sorted(df["city"].dropna().unique()),
    default=sorted(df["city"].dropna().unique())
)

# Hour Band Filter
hour_bands = st.sidebar.multiselect(
    "Select Hour Band",
    ["Night", "Morning", "Afternoon", "Evening"],
    default=["Night", "Morning", "Afternoon", "Evening"]
)

# Week Filter
weeks = st.sidebar.multiselect(
    "Select Week",
    sorted(df["week"].dropna().unique()),
    default=sorted(df["week"].dropna().unique())
)

# Experiment Group Filter
experiment_groups = st.sidebar.multiselect(
    "Select Experiment Group",
    sorted(df["experiment_group"].unique()),
    default=sorted(df["experiment_group"].unique())
)

# Apply Filters
filtered = df[
    (df["city"].isin(cities)) &
    (df["hour_band"].astype(str).isin(hour_bands)) &
    (df["week"].isin(weeks)) &
    (df["experiment_group"].isin(experiment_groups))
]
# KPI METRICS
total_orders = filtered["order_id"].nunique()
total_gmv = filtered["gmv"].sum()
aov = filtered["gmv"].mean()
avg_margin = filtered["contribution_margin"].mean()

on_time = (
    filtered["delivered_minutes"] <=
    filtered["promised_minutes"]
).mean() * 100

st.header("Business KPIs")
# NIGHT SPECIFIC KPIs
night_data = filtered[filtered["is_night"] == True]

st.header("🌙 Night Business KPIs")

n1, n2, n3, n4, n5, n6 = st.columns(6)

night_orders = night_data["order_id"].nunique()
night_gmv = night_data["gmv"].sum()
night_aov = night_data["gmv"].mean()

night_on_time = (
    night_data["delivered_minutes"] <=
    night_data["promised_minutes"]
).mean() * 100

night_margin = night_data["contribution_margin"].mean()

night_customer_orders = (
    night_data.groupby("customer_id")["order_id"].nunique()
)

night_repeat_rate = (
    (night_customer_orders >= 2).sum()
    / len(night_customer_orders) * 100
)

n1.metric("Night Orders", f"{night_orders:,}")
n2.metric("Night GMV", f"₹{night_gmv:,.0f}")
n3.metric("Night AOV", f"₹{night_aov:,.2f}")
n4.metric("Night On-Time", f"{night_on_time:.2f}%")
n5.metric("Night Avg Margin", f"₹{night_margin:,.2f}")
n6.metric("Night Repeat Rate", f"{night_repeat_rate:.2f}%")

c1, c2, c3, c4, c5 = st.columns(5)

c1.metric("Total Orders", f"{total_orders:,}")
c2.metric("Total GMV", f"₹{total_gmv:,.0f}")
c3.metric("AOV", f"₹{aov:,.2f}")
c4.metric("Avg Margin / Order", f"₹{avg_margin:,.2f}")
c5.metric("On-Time Delivery", f"{on_time:.2f}%")

# CITY ANALYSIS
st.header("City-wise Performance")

city_summary = (
    filtered.groupby("city")
    .agg(
        Orders=("order_id", "nunique"),
        GMV=("gmv", "sum"),
        Margin=("contribution_margin", "mean")
    )
    .reset_index()
)

st.plotly_chart(
    px.bar(
        city_summary,
        x="city",
        y="Orders",
        title="Total Orders by City",
        text_auto=True
    ).update_layout(height=400),
    use_container_width=True
)

# CITY-WISE NIGHT PROFITABILITY

st.header("🌙 City-wise Night Profitability")

night_city_summary = (
    night_data.groupby("city")
    .agg(
        Night_Orders=("order_id", "nunique"),
        Night_Avg_Margin=("contribution_margin", "mean"),
        Night_Total_Margin=("contribution_margin", "sum")
    )
    .reset_index()
    .sort_values("Night_Avg_Margin")
)

st.plotly_chart(
    px.bar(
        night_city_summary,
        x="Night_Avg_Margin",
        y="city",
        orientation="h",
        title="Average Night Contribution Margin per Order",
        text_auto=".2f"
    ).update_layout(height=400),
    use_container_width=True
)

st.dataframe(night_city_summary, use_container_width=True)

# HOUR BAND ANALYSIS
st.header("Hour Band Analysis")

hour_summary = (
    filtered.groupby("hour_band", observed=True)
    .agg(
        Orders=("order_id", "nunique"),
        Margin=("contribution_margin", "mean")
    )
    .reset_index()
)

st.plotly_chart(
    px.bar(
        hour_summary,
        x="hour_band",
        y="Margin",
        title="Average Contribution Margin by Hour Band",
        text_auto=".2f"
    ).update_layout(height=400),
    use_container_width=True
)

# NIGHT VS DAY
st.header("Night vs Day Comparison")

night_day = (
    filtered.groupby("is_night")
    .agg(
        Orders=("order_id", "nunique"),
        Avg_Margin=("contribution_margin", "mean"),
        GMV=("gmv", "sum")
    )
    .reset_index()
)

night_day["Period"] = night_day["is_night"].map(
    {True: "Night", False: "Day"}
)

st.dataframe(
    night_day[["Period", "Orders", "GMV", "Avg_Margin"]],
    use_container_width=True
)

st.subheader("Profitability Insight")

night_margin = night_day.loc[
    night_day["Period"] == "Night", "Avg_Margin"
].iloc[0]

day_margin = night_day.loc[
    night_day["Period"] == "Day", "Avg_Margin"
].iloc[0]

col1, col2 = st.columns(2)

col1.metric("Night Avg Margin / Order", f"₹{night_margin:,.2f}")
col2.metric("Day Avg Margin / Order", f"₹{day_margin:,.2f}")

if night_margin < 0:
    st.warning("Night orders are currently loss-making on average.")
else:
    st.success("Night orders are profitable on average.")

# DATA TABLE
st.header("Detailed Order Data")

st.dataframe(filtered.head(100), use_container_width=True)
st.caption(f"Showing first 100 of {len(filtered):,} filtered orders")

# DATA TABLE - DRILL DOWN
st.header("Detailed Order Data")

st.subheader("Explore Filtered Orders")

st.dataframe(
    filtered,
    use_container_width=True,
    height=400
)

st.caption(
    f"Showing {len(filtered):,} filtered orders"
)
st.caption("Zippto Night Owl | Data Analyst Project")
