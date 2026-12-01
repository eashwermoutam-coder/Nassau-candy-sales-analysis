from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Nassau Candy Profitability", layout="wide")
st.title("Nassau Candy – Product Profitability Dashboard")

DEFAULT_CSV = Path(__file__).resolve().parent / "nassau_candy_cleaned.csv"

uploaded_file = st.sidebar.file_uploader("Upload custom CSV (optional)", type=["csv"])
if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
elif DEFAULT_CSV.exists():
    df = pd.read_csv(DEFAULT_CSV)
else:
    st.error("nassau_candy_cleaned.csv not found. Place it in the same folder as this script or upload it in the sidebar.")
    st.stop()

for c in ["Order Date", "Ship Date"]:
    if c in df.columns:
        df[c] = pd.to_datetime(df[c], errors="coerce", format="mixed")

df = df.dropna(subset=["Order Date"])

date_min, date_max = df["Order Date"].min(), df["Order Date"].max()
date_range = st.sidebar.date_input("Order date range", (date_min.date(), date_max.date()))
divisions = st.sidebar.multiselect(
    "Division",
    sorted(df["Division"].dropna().unique()),
    default=sorted(df["Division"].dropna().unique()),
)
threshold = st.sidebar.slider("Minimum product margin (%)", 0, 100, 0)
search = st.sidebar.text_input("Search product")

mask = df["Division"].isin(divisions)
if len(date_range) == 2:
    mask &= df["Order Date"].dt.date.between(date_range[0], date_range[1])

filtered = df[mask].copy()
if search:
    filtered = filtered[filtered["Product Name"].str.contains(search, case=False, na=False)]

if filtered.empty:
    st.warning("No data for selected filters.")
    st.stop()

sales = filtered["Sales"].sum()
profit = filtered["Gross Profit"].sum()
margin = (profit / sales * 100) if sales else 0
units = filtered["Units"].sum()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Sales", f"${sales:,.2f}")
c2.metric("Gross profit", f"${profit:,.2f}")
c3.metric("Gross margin", f"{margin:.2f}%")
c4.metric("Units", f"{units:,}")

p = (
    filtered.groupby(["Division", "Product Name"], as_index=False)
    .agg(
        Sales=("Sales", "sum"),
        Cost=("Cost", "sum"),
        Profit=("Gross Profit", "sum"),
        Units=("Units", "sum"),
    )
)
p["Margin %"] = (p["Profit"] / p["Sales"] * 100).where(p["Sales"] != 0, 0)
p = p[p["Margin %"] >= threshold]

if p.empty:
    st.warning("No products meet the minimum margin threshold.")
    st.stop()

st.subheader("Product profitability leaderboard")
st.dataframe(p.sort_values("Profit", ascending=False), use_container_width=True)

col1, col2 = st.columns(2)
col1.plotly_chart(
    px.bar(
        p.sort_values("Profit", ascending=False).head(10),
        x="Product Name",
        y="Profit",
        title="Top products by gross profit",
    ),
    use_container_width=True,
)
col2.plotly_chart(
    px.bar(
        p.sort_values("Margin %", ascending=False).head(10),
        x="Product Name",
        y="Margin %",
        title="Top products by margin",
    ),
    use_container_width=True,
)

d = filtered.groupby("Division", as_index=False).agg(
    Sales=("Sales", "sum"),
    Profit=("Gross Profit", "sum"),
)
d["Margin %"] = (d["Profit"] / d["Sales"] * 100).where(d["Sales"] != 0, 0)

st.subheader("Division performance")
st.plotly_chart(px.bar(d, x="Division", y=["Sales", "Profit"], barmode="group"), use_container_width=True)
st.plotly_chart(px.bar(d, x="Division", y="Margin %", title="Gross margin by division"), use_container_width=True)

st.subheader("Cost and margin diagnostics")
p["Bubble Size"] = p["Profit"].clip(lower=0)
st.plotly_chart(
    px.scatter(
        p,
        x="Sales",
        y="Margin %",
        size="Bubble Size",
        color="Division",
        hover_name="Product Name",
        hover_data={"Bubble Size": False, "Profit": ":,.2f"},
    ),
    use_container_width=True,
)

st.subheader("Profit concentration")
pareto = p.sort_values("Profit", ascending=False).copy()
total_p = pareto["Profit"].sum()
pareto["Cumulative profit %"] = (pareto["Profit"].cumsum() / total_p * 100) if total_p else 0
st.plotly_chart(px.line(pareto, x="Product Name", y="Cumulative profit %", markers=True), use_container_width=True)

st.subheader("Monthly trend")
filtered["Month"] = filtered["Order Date"].dt.to_period("M").astype(str)
m = filtered.groupby("Month", as_index=False).agg(
    Sales=("Sales", "sum"),
    Profit=("Gross Profit", "sum"),
)
st.plotly_chart(px.line(m, x="Month", y=["Sales", "Profit"]), use_container_width=True)
