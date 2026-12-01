import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="Nassau Candy Profitability Dashboard", layout="wide")
st.title("Nassau Candy Distributor")
st.subheader("Product Line Profitability & Margin Performance Analysis")
st.caption("Explore revenue, cost, gross profit, margin, division performance and product concentration.")

@st.cache_data
def load_data():
    root = Path(__file__).resolve().parent
    candidates = [
        root / "Nassau_Candy_Final_Project.csv",
        root / "Nassau Candy Distributor.csv",
        root / "data" / "nassau_candy_cleaned.csv",
        root / "data" / "nassau_candy_raw.csv",
    ]
    csv_path = next((p for p in candidates if p.exists()), None)
    if csv_path is None:
        csv_files = list(root.glob("*.csv"))
        if csv_files:
            csv_path = csv_files[0]
    if csv_path is None:
        return None, "CSV dataset not found. Upload Nassau_Candy_Final_Project.csv beside app.py in your GitHub repository."

    data = pd.read_csv(csv_path)
    required = {"Sales", "Cost", "Gross Profit", "Units", "Division", "Product Name", "Order Date"}
    missing = required - set(data.columns)
    if missing:
        return None, f"The dataset is missing required columns: {', '.join(sorted(missing))}"

    for col in ["Sales", "Cost", "Gross Profit", "Units"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")
    data["Order Date"] = pd.to_datetime(data["Order Date"], dayfirst=True, errors="coerce")
    if "Ship Date" in data.columns:
        data["Ship Date"] = pd.to_datetime(data["Ship Date"], dayfirst=True, errors="coerce")
    data["Division"] = data["Division"].astype("string").str.strip()
    data["Product Name"] = data["Product Name"].astype("string").str.strip()
    data = data.dropna(subset=["Sales", "Cost", "Gross Profit", "Units", "Division", "Product Name"])
    data = data[(data["Sales"] > 0) & (data["Units"] > 0)]
    data["Gross Margin (%)"] = data["Gross Profit"] / data["Sales"] * 100
    data["Profit per Unit"] = data["Gross Profit"] / data["Units"]
    return data, str(csv_path.name)

df, source = load_data()
if df is None:
    st.error(source)
    st.stop()

st.sidebar.header("Dashboard filters")
valid_dates = df["Order Date"].dropna()
if not valid_dates.empty:
    min_date, max_date = valid_dates.min().date(), valid_dates.max().date()
    selected_dates = st.sidebar.date_input("Order date range", value=(min_date, max_date), min_value=min_date, max_value=max_date)
else:
    selected_dates = None
all_divisions = sorted(df["Division"].dropna().unique().tolist())
selected_divisions = st.sidebar.multiselect("Division", all_divisions, default=all_divisions)
margin_threshold = st.sidebar.slider("Minimum gross margin (%)", min_value=0, max_value=100, value=0, step=1)
product_search = st.sidebar.text_input("Search product")

filtered = df.copy()
if selected_dates and isinstance(selected_dates, tuple) and len(selected_dates) == 2 and "Order Date" in filtered:
    start, end = selected_dates
    filtered = filtered[filtered["Order Date"].dt.date.between(start, end)]
filtered = filtered[filtered["Division"].isin(selected_divisions)]
filtered = filtered[filtered["Gross Margin (%)"] >= margin_threshold]
if product_search:
    filtered = filtered[filtered["Product Name"].str.contains(product_search, case=False, na=False)]
if filtered.empty:
    st.warning("No rows match these filters. Please change the filters in the sidebar.")
    st.stop()

revenue = filtered["Sales"].sum()
cost = filtered["Cost"].sum()
profit = filtered["Gross Profit"].sum()
units = filtered["Units"].sum()
margin = profit / revenue * 100 if revenue else 0
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Revenue", f"${revenue:,.2f}")
k2.metric("Gross profit", f"${profit:,.2f}")
k3.metric("Total cost", f"${cost:,.2f}")
k4.metric("Gross margin", f"{margin:.2f}%")
k5.metric("Units", f"{units:,.0f}")
st.caption(f"Dataset loaded: {source} | Records displayed: {len(filtered):,}")

tab1, tab2, tab3, tab4 = st.tabs(["Product profitability", "Division performance", "Cost & margin diagnostics", "Profit concentration"])
with tab1:
    st.subheader("Product-level profitability leaderboard")
    products = filtered.groupby(["Product Name", "Division"], as_index=False).agg(
        Revenue=("Sales", "sum"), Cost=("Cost", "sum"), Gross_Profit=("Gross Profit", "sum"), Units=("Units", "sum"))
    products["Gross Margin (%)"] = products["Gross_Profit"] / products["Revenue"] * 100
    products["Profit per Unit"] = products["Gross_Profit"] / products["Units"]
    products = products.sort_values("Gross_Profit", ascending=False)
    left, right = st.columns(2)
    with left:
        st.plotly_chart(px.bar(products.head(10), x="Product Name", y="Gross_Profit", color="Division", title="Top 10 products by gross profit"), use_container_width=True)
    with right:
        best_margin = products.sort_values("Gross Margin (%)", ascending=False).head(10)
        st.plotly_chart(px.bar(best_margin, x="Product Name", y="Gross Margin (%)", color="Division", title="Top 10 products by gross margin"), use_container_width=True)
    st.dataframe(products.rename(columns={"Gross_Profit": "Gross Profit"}), use_container_width=True, hide_index=True)
with tab2:
    st.subheader("Division-level performance")
    divisions = filtered.groupby("Division", as_index=False).agg(Revenue=("Sales", "sum"), Gross_Profit=("Gross Profit", "sum"), Cost=("Cost", "sum"))
    divisions["Gross Margin (%)"] = divisions["Gross_Profit"] / divisions["Revenue"] * 100
    left, right = st.columns(2)
    with left:
        st.plotly_chart(px.bar(divisions, x="Division", y=["Revenue", "Gross_Profit"], barmode="group", title="Revenue vs gross profit by division"), use_container_width=True)
    with right:
        st.plotly_chart(px.bar(divisions, x="Division", y="Gross Margin (%)", title="Gross margin by division"), use_container_width=True)
    st.dataframe(divisions.rename(columns={"Gross_Profit": "Gross Profit"}), use_container_width=True, hide_index=True)
with tab3:
    st.subheader("Cost vs sales diagnostics")
    scatter = filtered.copy()
    st.plotly_chart(px.scatter(scatter, x="Sales", y="Cost", color="Gross Margin (%)", hover_name="Product Name", title="Order-level sales vs cost"), use_container_width=True)
    risk = filtered.groupby(["Product Name", "Division"], as_index=False).agg(Revenue=("Sales", "sum"), Gross_Profit=("Gross Profit", "sum"), Cost=("Cost", "sum"))
    risk["Gross Margin (%)"] = risk["Gross_Profit"] / risk["Revenue"] * 100
    risk["Review status"] = risk["Gross Margin (%)"].apply(lambda x: "Review margin" if x < 40 else ("Monitor" if x < 60 else "Healthy"))
    st.caption("Screening guide only: below 40% = review; 40–60% = monitor; above 60% = healthy. These are illustrative thresholds, not company targets.")
    st.dataframe(risk.sort_values("Gross Margin (%)").rename(columns={"Gross_Profit": "Gross Profit"}), use_container_width=True, hide_index=True)
with tab4:
    st.subheader("Pareto / contribution analysis")
    metric_label = st.selectbox("Rank products by", ["Gross profit", "Revenue"])
    metric_col = "Gross Profit" if metric_label == "Gross profit" else "Revenue"
    pareto = filtered.groupby("Product Name", as_index=False).agg(Revenue=("Sales", "sum"), **{"Gross Profit": ("Gross Profit", "sum")})
    pareto = pareto.sort_values(metric_col, ascending=False)
    total_metric = pareto[metric_col].sum()
    pareto["Cumulative contribution (%)"] = pareto[metric_col].cumsum() / total_metric * 100 if total_metric else 0
    st.plotly_chart(px.bar(pareto, x="Product Name", y=metric_col, title=f"Products ranked by {metric_label.lower()}"), use_container_width=True)
    st.plotly_chart(px.line(pareto, x="Product Name", y="Cumulative contribution (%)", markers=True, title="Cumulative contribution (Pareto curve)"), use_container_width=True)
    st.dataframe(pareto, use_container_width=True, hide_index=True)

st.divider()
st.caption("Unified Mentor project | Product Line Profitability & Margin Performance Analysis")
