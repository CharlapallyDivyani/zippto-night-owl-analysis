import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Zippto Night Owl Analytics", layout="wide")
st.title("Zippto Night Owl: Unit Economics & Experiment Dashboard")

@st.cache_data
def load_data():
    df = pd.read_csv("zippto_since_launch_clean.csv")
    df["var_cm"] = df["net_revenue"] - df["rider_cost_per_order"] - 7.0
    return df

df = load_data()

# Sidebar Filters (Mandatory M5)
st.sidebar.header("Filters")
cities = st.sidebar.multiselect("City", sorted(df["city_clean"].unique()), default=sorted(df["city_clean"].unique()))
bands  = st.sidebar.multiselect("Hour Band", sorted(df["hour_band"].unique()), default=sorted(df["hour_band"].unique()))
weeks  = st.sidebar.multiselect("Week #", sorted(df["week_num"].unique()), default=sorted(df["week_num"].unique()))
groups = st.sidebar.multiselect("Experiment Group", sorted(df["experiment_group"].dropna().unique()), default=sorted(df["experiment_group"].dropna().unique()))

f = df[
    (df["city_clean"].isin(cities)) &
    (df["hour_band"].isin(bands)) &
    (df["week_num"].isin(weeks)) &
    (df["experiment_group"].isin(groups))
].copy()

# Fixed night store cost allocated to filtered night orders (₹2,300/store/night, 4 night stores/city, 7 nights/week)
n_night_orders = (f["hour_band"] == "Night (00-04 IST)").sum()
fixed_night_cost = len(cities) * 4 * len(weeks) * 7 * 2300.0 if "Night (00-04 IST)" in bands else 0.0
total_cm = f["var_cm"].sum() - fixed_night_cost

# KPI Row
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Delivered Orders", f"{len(f):,}")
c2.metric("Net GMV", f"₹{f['net_gmv'].sum():,.0f}")
c3.metric("AOV (GMV)", f"₹{f['gmv'].mean():,.2f}" if len(f) else "—")
c4.metric("CM / Order", f"₹{total_cm/len(f):,.2f}" if len(f) else "—")
c5.metric("On-Time %", f"{100*f['on_time'].mean():.2f}%" if len(f) else "—")
cust_cnt = f.groupby("customer_id")["order_id"].count()
repeat_pct = 100.0 * (cust_cnt >= 2).sum() / len(cust_cnt) if len(cust_cnt) else 0.0
c6.metric("Repeat Rate (2+)", f"{repeat_pct:.2f}%")

st.divider()

# Charts
col_a, col_b = st.columns(2)
with col_a:
    st.subheader("Variable CM / Order by Hour (IST)")
    hr = f.groupby(["hour_ist", "hour_band"])["var_cm"].mean().reset_index()
    fig1 = px.bar(hr, x="hour_ist", y="var_cm", color="hour_band", labels={"hour_ist": "Hour (IST)", "var_cm": "Var CM / Order (₹)"})
    st.plotly_chart(fig1, use_container_width=True)

with col_b:
    st.subheader("Orders by Week & Experiment Group")
    wk = f.groupby(["week_num", "experiment_group"])["order_id"].count().reset_index()
    fig2 = px.line(wk, x="week_num", y="order_id", color="experiment_group", markers=True, labels={"week_num": "Week #", "order_id": "Orders"})
    st.plotly_chart(fig2, use_container_width=True)

st.subheader("City Drill-Down")
city_tbl = f.groupby("city_clean").agg(
    orders=("order_id", "count"),
    net_gmv=("net_gmv", "sum"),
    aov=("gmv", "mean"),
    var_cm_per_order=("var_cm", "mean"),
    on_time_pct=("on_time", lambda x: 100*x.mean())
).reset_index()
st.dataframe(city_tbl.style.format({"net_gmv": "₹{:,.0f}", "aov": "₹{:,.2f}", "var_cm_per_order": "₹{:,.2f}", "on_time_pct": "{:.2f}%"}), use_container_width=True)
