import pandas as pd
import streamlit as st
import plotly.express as px

st.set_page_config(
    page_title="Interactive Business Dashboard",
    page_icon="📊",
    layout="wide"
)

@st.cache_data
def load_data():
    customers = pd.read_csv("customers.csv")
    orders = pd.read_csv("orders.csv")
    returns = pd.read_csv("returns.csv")

    orders["Order Date"] = pd.to_datetime(orders["Order Date"], format="%m/%d/%y", errors="coerce")
    orders["Ship Date"] = pd.to_datetime(orders["Ship Date"], format="%m/%d/%y", errors="coerce")

    # Build a stable customer-to-region mapping.
    # The customer file has repeated Customer ID values, so this avoids duplicating order rows.
    customer_region_map = (
        customers.groupby("Customer ID")["Region"]
        .agg(lambda s: s.mode().sort_values().iloc[0] if not s.mode().empty else "Unknown")
        .rename("Region")
        .reset_index()
    )

    df = orders.merge(customer_region_map, on="Customer ID", how="left")
    df["Region"] = df["Region"].fillna("Unknown")

    returned_orders = returns[["Order ID"]].drop_duplicates().copy()
    returned_orders["Returned Flag"] = 1

    df = df.merge(returned_orders, on="Order ID", how="left")
    df["Returned Flag"] = df["Returned Flag"].fillna(0).astype(int)
    df["Returned"] = df["Returned Flag"].map({1: "Returned", 0: "Not Returned"})

    return customers, orders, returns, df

customers, orders, returns, df = load_data()

st.title("📊 Interactive Business Dashboard")
st.caption("Customer, orders, and returns analysis with Streamlit + Plotly")

# Sidebar filters
st.sidebar.header("Filters")

regions = ["All"] + sorted(df["Region"].dropna().unique().tolist())
categories = ["All"] + sorted(df["Category"].dropna().unique().tolist())

selected_region = st.sidebar.selectbox("Region", regions, index=0)
selected_category = st.sidebar.selectbox("Category", categories, index=0)

min_date = df["Order Date"].min().date()
max_date = df["Order Date"].max().date()
start_date, end_date = st.sidebar.date_input(
    "Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if isinstance(start_date, tuple) or isinstance(end_date, tuple):
    # Safety for unexpected widget behavior
    start_date = min_date
    end_date = max_date

filtered = df.copy()
filtered = filtered[
    (filtered["Order Date"].dt.date >= start_date) &
    (filtered["Order Date"].dt.date <= end_date)
]

if selected_region != "All":
    filtered = filtered[filtered["Region"] == selected_region]

if selected_category != "All":
    filtered = filtered[filtered["Category"] == selected_category]

# KPIs
total_sales = filtered["Sales"].sum()
total_profit = filtered["Profit"].sum()
unique_orders = filtered["Order ID"].nunique()
returned_orders = filtered.loc[filtered["Returned Flag"] == 1, "Order ID"].nunique()
return_rate = (returned_orders / unique_orders * 100) if unique_orders else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Sales", f"${total_sales:,.2f}")
c2.metric("Total Profit", f"${total_profit:,.2f}")
c3.metric("Unique Orders", f"{unique_orders:,}")
c4.metric("Return Rate", f"{return_rate:.2f}%")

# Monthly sales line chart
monthly_sales = (
    filtered.groupby(filtered["Order Date"].dt.to_period("M"))["Sales"]
    .sum()
    .sort_index()
    .reset_index()
)
monthly_sales["Order Date"] = monthly_sales["Order Date"].astype(str)

fig_line = px.line(
    monthly_sales,
    x="Order Date",
    y="Sales",
    markers=True,
    title="Monthly Sales Over Time"
)
fig_line.update_layout(xaxis_title="Month", yaxis_title="Sales")

# Sales by region bar chart
sales_by_region = (
    filtered.groupby("Region", as_index=False)["Sales"]
    .sum()
    .sort_values("Sales", ascending=False)
)
fig_bar = px.bar(
    sales_by_region,
    x="Region",
    y="Sales",
    title="Total Sales by Region",
    text_auto=".2s"
)
fig_bar.update_layout(xaxis_title="Region", yaxis_title="Sales")

# Discount vs profit scatter
fig_scatter = px.scatter(
    filtered,
    x="Discount",
    y="Profit",
    color="Category",
    hover_data=["Order ID", "Region", "Product Name"],
    title="Discount vs Profit"
)
fig_scatter.update_layout(xaxis_title="Discount", yaxis_title="Profit")

# Return share pie chart
return_summary = (
    filtered.groupby("Returned", as_index=False)["Order ID"]
    .nunique()
    .rename(columns={"Order ID": "Orders"})
)
fig_pie = px.pie(
    return_summary,
    names="Returned",
    values="Orders",
    title="Returned vs Not Returned Orders"
)

# Profit by category box plot
fig_box = px.box(
    filtered,
    x="Category",
    y="Profit",
    color="Category",
    title="Profit by Category"
)
fig_box.update_layout(xaxis_title="Category", yaxis_title="Profit", showlegend=False)

# Layout
st.plotly_chart(fig_line, use_container_width=True)

row1_col1, row1_col2 = st.columns(2)
with row1_col1:
    st.plotly_chart(fig_bar, use_container_width=True)
with row1_col2:
    st.plotly_chart(fig_box, use_container_width=True)

row2_col1, row2_col2 = st.columns(2)
with row2_col1:
    st.plotly_chart(fig_scatter, use_container_width=True)
with row2_col2:
    st.plotly_chart(fig_pie, use_container_width=True)

# Data quality / summary section
with st.expander("Data Summary and Modeling Notes"):
    st.write(f"customers.csv: {customers.shape[0]:,} rows × {customers.shape[1]} columns")
    st.write(f"orders.csv: {orders.shape[0]:,} rows × {orders.shape[1]} columns")
    st.write(f"returns.csv: {returns.shape[0]:,} rows × {returns.shape[1]} columns")
    st.write(f"Unique customer IDs in orders: {orders['Customer ID'].nunique():,}")
    st.write(f"Unique returned orders: {returns['Order ID'].nunique():,}")
    st.write(
        "Note: customers.csv contains repeated Customer ID values, so the app uses a stable "
        "region mapping per customer to avoid duplicating order rows during the merge."
    )

st.download_button(
    label="Download filtered data as CSV",
    data=filtered.to_csv(index=False).encode("utf-8"),
    file_name="filtered_dashboard_data.csv",
    mime="text/csv"
)
