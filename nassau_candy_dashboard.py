import streamlit as st
import pandas as pd
import plotly.express as px
st.set_page_config(page_title="Nassau Candy Profitability",layout="wide")
st.title("Nassau Candy – Product Profitability Dashboard")
file=st.file_uploader("Upload Nassau Candy CSV",type=["csv"])
if file is None:
 st.info("Upload the original CSV to explore the dashboard."); st.stop()
df=pd.read_csv(file)
for c in ["Order Date","Ship Date"]: df[c]=pd.to_datetime(df[c],errors="coerce",dayfirst=True)
df["Gross Margin %"]=df["Gross Profit"]/df["Sales"]*100
df["Profit per Unit"]=df["Gross Profit"]/df["Units"]
date_min,date_max=df["Order Date"].min(),df["Order Date"].max()
date_range=st.sidebar.date_input("Order date range",(date_min.date(),date_max.date()))
divisions=st.sidebar.multiselect("Division",sorted(df["Division"].unique()),default=sorted(df["Division"].unique()))
threshold=st.sidebar.slider("Minimum product margin (%)",0,100,0)
search=st.sidebar.text_input("Search product")
mask=df["Division"].isin(divisions)
if len(date_range)==2: mask &= df["Order Date"].dt.date.between(date_range[0],date_range[1])
filtered=df[mask].copy()
if search: filtered=filtered[filtered["Product Name"].str.contains(search,case=False,na=False)]
if filtered.empty: st.warning("No data for selected filters."); st.stop()
sales=filtered["Sales"].sum(); profit=filtered["Gross Profit"].sum(); margin=profit/sales*100 if sales else 0; units=filtered["Units"].sum()
c1,c2,c3,c4=st.columns(4)
c1.metric("Sales",f"${sales:,.2f}"); c2.metric("Gross profit",f"${profit:,.2f}"); c3.metric("Gross margin",f"{margin:.2f}%"); c4.metric("Units",f"{units:,}")
p=filtered.groupby(["Division","Product Name"]).agg(Sales=("Sales","sum"),Cost=("Cost","sum"),Profit=("Gross Profit","sum"),Units=("Units","sum")).reset_index()
p["Margin %"]=p["Profit"]/p["Sales"]*100; p=p[p["Margin %"]>=threshold]
st.subheader("Product profitability leaderboard"); st.dataframe(p.sort_values("Profit",ascending=False),use_container_width=True)
col1,col2=st.columns(2)
col1.plotly_chart(px.bar(p.sort_values("Profit",ascending=False).head(10),x="Product Name",y="Profit",title="Top products by gross profit"),use_container_width=True)
col2.plotly_chart(px.bar(p.sort_values("Margin %",ascending=False).head(10),x="Product Name",y="Margin %",title="Top products by margin"),use_container_width=True)
d=filtered.groupby("Division").agg(Sales=("Sales","sum"),Profit=("Gross Profit","sum")).reset_index(); d["Margin %"]=d["Profit"]/d["Sales"]*100
st.subheader("Division performance"); st.plotly_chart(px.bar(d,x="Division",y=["Sales","Profit"],barmode="group"),use_container_width=True)
st.plotly_chart(px.bar(d,x="Division",y="Margin %",title="Gross margin by division"),use_container_width=True)
st.subheader("Cost and margin diagnostics"); st.plotly_chart(px.scatter(p,x="Sales",y="Margin %",size="Profit",color="Division",hover_name="Product Name"),use_container_width=True)
st.subheader("Profit concentration")
pareto=p.sort_values("Profit",ascending=False).copy(); pareto["Cumulative profit %"]=pareto["Profit"].cumsum()/pareto["Profit"].sum()*100
st.plotly_chart(px.line(pareto,x="Product Name",y="Cumulative profit %",markers=True),use_container_width=True)
st.subheader("Monthly trend"); filtered["Month"]=filtered["Order Date"].dt.to_period("M").astype(str)
m=filtered.groupby("Month").agg(Sales=("Sales","sum"),Profit=("Gross Profit","sum")).reset_index()
st.plotly_chart(px.line(m,x="Month",y=["Sales","Profit"]),use_container_width=True)
