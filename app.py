import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="Nassau Candy | Profitability", page_icon="🍬", layout="wide")
st.title("🍬 Nassau Candy Distributor")
st.subheader("Product Line Profitability & Margin Performance Analysis")

@st.cache_data
def load_data():
    path = Path(__file__).parent / "data" / "nassau_candy_cleaned.csv"
    d = pd.read_csv(path, parse_dates=["Order Date", "Ship Date"])
    return d

df = load_data()
st.sidebar.header("Dashboard filters")
min_date, max_date = df["Order Date"].min().date(), df["Order Date"].max().date()
date_range = st.sidebar.date_input("Order date range", value=(min_date, max_date), min_value=min_date, max_value=max_date)
divisions = st.sidebar.multiselect("Division", sorted(df["Division"].dropna().unique()), default=sorted(df["Division"].dropna().unique()))
threshold = st.sidebar.slider("Minimum gross margin (%)", 0, 100, 0, 1)
search = st.sidebar.text_input("Search product")

if isinstance(date_range, tuple) and len(date_range) == 2:
    start, end = date_range
    filtered = df[(df["Order Date"].dt.date >= start) & (df["Order Date"].dt.date <= end)]
else:
    filtered = df.copy()
filtered = filtered[filtered["Division"].isin(divisions)]
filtered = filtered[filtered["Gross Margin (%)"] >= threshold]
if search:
    filtered = filtered[filtered["Product Name"].str.contains(search, case=False, na=False)]

if filtered.empty:
    st.warning("No records match the selected filters. Change the filters and try again.")
    st.stop()

sales = filtered["Sales"].sum()
profit = filtered["Gross Profit"].sum()
cost = filtered["Cost"].sum()
units = filtered["Units"].sum()
margin = profit / sales * 100 if sales else 0
c1,c2,c3,c4,c5 = st.columns(5)
c1.metric("Revenue", f"${sales:,.2f}")
c2.metric("Gross profit", f"${profit:,.2f}")
c3.metric("Total cost", f"${cost:,.2f}")
c4.metric("Gross margin", f"{margin:.2f}%")
c5.metric("Units", f"{units:,.0f}")

tab1, tab2, tab3, tab4 = st.tabs(["Product overview","Division performance","Cost & margin diagnostics","Profit concentration"])
with tab1:
    st.markdown("### Product-level profitability leaderboard")
    p = filtered.groupby(["Product Name","Division"], as_index=False).agg(
        Sales=("Sales","sum"), Gross_Profit=("Gross Profit","sum"), Cost=("Cost","sum"), Units=("Units","sum"))
    p["Gross Margin (%)"] = p["Gross_Profit"] / p["Sales"] * 100
    p["Profit per Unit"] = p["Gross_Profit"] / p["Units"]
    p = p.sort_values("Gross_Profit", ascending=False)
    st.dataframe(p.rename(columns={"Gross_Profit":"Gross Profit"}), use_container_width=True)
    col1,col2 = st.columns(2)
    with col1:
        st.plotly_chart(px.bar(p.sort_values("Gross_Profit", ascending=False).head(10),
            x="Product Name", y="Gross_Profit", color="Division", title="Top products by gross profit"), use_container_width=True)
    with col2:
        st.plotly_chart(px.bar(p.sort_values("Gross Margin (%)", ascending=False).head(10),
            x="Product Name", y="Gross Margin (%)", color="Division", title="Top products by gross margin"), use_container_width=True)

with tab2:
    st.markdown("### Division performance")
    div = filtered.groupby("Division", as_index=False).agg(Sales=("Sales","sum"), Gross_Profit=("Gross Profit","sum"), Cost=("Cost","sum"))
    div["Gross Margin (%)"] = div["Gross_Profit"] / div["Sales"] * 100
    a,b = st.columns(2)
    with a:
        st.plotly_chart(px.bar(div, x="Division", y=["Sales","Gross_Profit"], barmode="group", title="Revenue vs gross profit"), use_container_width=True)
    with b:
        st.plotly_chart(px.bar(div, x="Division", y="Gross Margin (%)", title="Gross margin by division"), use_container_width=True)
    st.dataframe(div, use_container_width=True)

with tab3:
    st.markdown("### Cost vs sales and margin risk")
    scatter = filtered.copy()
    st.plotly_chart(px.scatter(scatter, x="Sales", y="Cost", color="Gross Margin (%)",
        hover_name="Product Name", size="Units", title="Order-level cost vs sales"), use_container_width=True)
    risk = filtered.groupby(["Product Name","Division"], as_index=False).agg(
        Sales=("Sales","sum"), Gross_Profit=("Gross Profit","sum"), Cost=("Cost","sum"))
    risk["Gross Margin (%)"] = risk["Gross_Profit"] / risk["Sales"] * 100
    risk["Review flag"] = risk["Gross Margin (%)"].apply(lambda x: "Review margin" if x < 40 else "Monitor" if x < 60 else "Healthy")
    st.dataframe(risk.sort_values("Gross Margin (%)"), use_container_width=True)

with tab4:
    st.markdown("### Pareto analysis")
    p = filtered.groupby("Product Name", as_index=False).agg(Sales=("Sales","sum"), Gross_Profit=("Gross Profit","sum"))
    metric = st.selectbox("Contribution metric", ["Gross_Profit","Sales"], format_func=lambda x: "Gross profit" if x=="Gross_Profit" else "Revenue")
    p = p.sort_values(metric, ascending=False)
    p["Cumulative contribution (%)"] = p[metric].cumsum() / p[metric].sum() * 100
    st.plotly_chart(px.bar(p, x="Product Name", y=metric, title="Product contribution (ranked)"), use_container_width=True)
    st.plotly_chart(px.line(p, x="Product Name", y="Cumulative contribution (%)", markers=True,
        title="Cumulative contribution / Pareto curve"), use_container_width=True)
    st.dataframe(p, use_container_width=True)

st.caption("Prepared for the Unified Mentor project. Interpret findings in light of the data-quality notes in the repository README.")
