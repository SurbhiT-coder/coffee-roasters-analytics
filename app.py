import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Afficionado Coffee Roasters Dashboard", page_icon="☕", layout="wide")

BUCKET_ORDER = ["Morning (6-11)", "Afternoon (12-16)", "Evening (17-20)"]


@st.cache_data
def load_data():
    df = pd.read_csv("coffee_clean.csv")
    df["time_bucket"] = pd.Categorical(df["time_bucket"], categories=BUCKET_ORDER, ordered=True)
    return df


df = load_data()

# ---------------- Sidebar filters ----------------
st.sidebar.header("Filters")

stores = st.sidebar.multiselect("Store Location", sorted(df["store_location"].unique()),
                                default=sorted(df["store_location"].unique()))
cats = st.sidebar.multiselect("Product Category", sorted(df["product_category"].unique()),
                              default=sorted(df["product_category"].unique()))
buckets = st.sidebar.multiselect("Time Bucket", BUCKET_ORDER, default=BUCKET_ORDER)
h_min, h_max = int(df["hour"].min()), int(df["hour"].max())
hours = st.sidebar.slider("Hour of Day", h_min, h_max, (h_min, h_max))

f = df[
    df["store_location"].isin(stores)
    & df["product_category"].isin(cats)
    & df["time_bucket"].isin(buckets)
    & df["hour"].between(hours[0], hours[1])
]

st.title("☕ Afficionado Coffee Roasters: Sales Dashboard")
st.caption("Sales Trend and Time-Based Performance Analysis (2025 transactions)")

if f.empty:
    st.warning("Selected filters mein koi data nahi hai. Sidebar se filters badlein.")
    st.stop()

# ---------------- KPIs ----------------
total_rev = f["revenue"].sum()
total_qty = f["transaction_qty"].sum()
n_tx = len(f)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Revenue", f"{total_rev:,.0f}")
k2.metric("Total Quantity", f"{total_qty:,}")
k3.metric("Transactions", f"{n_tx:,}")
k4.metric("Avg Revenue / Transaction", f"{total_rev / n_tx:.2f}")
k5.metric("Avg Quantity / Transaction", f"{total_qty / n_tx:.2f}")

st.divider()

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["Products", "Stores", "Time Analysis", "Distributions", "Data"]
)

# ---------------- Products ----------------
with tab1:
    c1, c2 = st.columns(2)

    cat = (f.groupby("product_category", as_index=False)
             .agg(revenue=("revenue", "sum"), quantity=("transaction_qty", "sum"))
             .sort_values("revenue", ascending=False))
    cat["share_%"] = (cat["revenue"] / cat["revenue"].sum() * 100).round(2)
    fig = px.bar(cat, x="product_category", y="revenue", text="share_%",
                 title="Revenue by Product Category",
                 labels={"product_category": "Product Category", "revenue": "Revenue"})
    c1.plotly_chart(fig, width="stretch")

    fig = px.bar(cat, x="product_category", y="quantity",
                 title="Quantity by Product Category",
                 labels={"product_category": "Product Category", "quantity": "Quantity"})
    c2.plotly_chart(fig, width="stretch")

    ptype = (f.groupby(["product_category", "product_type"], as_index=False)
               .agg(revenue=("revenue", "sum"), quantity=("transaction_qty", "sum"))
               .sort_values("revenue", ascending=False))
    if len(ptype) > 5:
        top_n = st.slider("Top N product types", 5, min(20, len(ptype)), min(10, len(ptype)))
    else:
        top_n = len(ptype)
    fig = px.bar(ptype.head(top_n), x="revenue", y="product_type", orientation="h",
                 color="product_category", title=f"Top {top_n} Product Types by Revenue",
                 labels={"revenue": "Revenue", "product_type": "Product Type"})
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig, width="stretch")

# ---------------- Stores ----------------
with tab2:
    store = (f.groupby("store_location", as_index=False)
               .agg(revenue=("revenue", "sum"), quantity=("transaction_qty", "sum"),
                    transactions=("transaction_id", "count")))
    store["avg_revenue_per_transaction"] = (store["revenue"] / store["transactions"]).round(2)
    store["share_%"] = (store["revenue"] / store["revenue"].sum() * 100).round(2)

    c1, c2 = st.columns(2)
    fig = px.bar(store, x="store_location", y="revenue", text="share_%",
                 title="Revenue by Store Location",
                 labels={"store_location": "Store Location", "revenue": "Revenue"})
    c1.plotly_chart(fig, width="stretch")

    fig = px.bar(store, x="store_location", y="avg_revenue_per_transaction",
                 title="Average Revenue per Transaction by Store",
                 labels={"store_location": "Store Location",
                         "avg_revenue_per_transaction": "Avg Revenue / Transaction"})
    c2.plotly_chart(fig, width="stretch")

    st.dataframe(store, width="stretch", hide_index=True)

    sc = (f.groupby(["store_location", "product_category"], as_index=False)["revenue"].sum())
    fig = px.bar(sc, x="store_location", y="revenue", color="product_category", barmode="stack",
                 title="Store Revenue by Product Category",
                 labels={"store_location": "Store Location", "revenue": "Revenue"})
    st.plotly_chart(fig, width="stretch")

# ---------------- Time analysis ----------------
with tab3:
    hourly = (f.groupby("hour", as_index=False)
                .agg(revenue=("revenue", "sum"), transactions=("transaction_id", "count")))
    peak = hourly.loc[hourly["revenue"].idxmax()]
    st.info(f"Peak hour (selected filters): **{int(peak['hour'])}:00**, revenue {peak['revenue']:,.0f}")

    c1, c2 = st.columns(2)
    fig = px.line(hourly, x="hour", y="revenue", markers=True, title="Revenue by Hour of Day",
                  labels={"hour": "Hour of Day", "revenue": "Revenue"})
    c1.plotly_chart(fig, width="stretch")

    fig = px.bar(hourly, x="hour", y="transactions", title="Transactions by Hour of Day",
                 labels={"hour": "Hour of Day", "transactions": "Transactions"})
    c2.plotly_chart(fig, width="stretch")

    bucket = (f.groupby("time_bucket", as_index=False, observed=True)
                .agg(revenue=("revenue", "sum"), transactions=("transaction_id", "count")))
    bucket["share_%"] = (bucket["revenue"] / bucket["revenue"].sum() * 100).round(2)
    fig = px.bar(bucket, x="time_bucket", y="revenue", text="share_%", title="Revenue by Time Bucket",
                 labels={"time_bucket": "Time Bucket", "revenue": "Revenue"})
    st.plotly_chart(fig, width="stretch")

    pivot = f.pivot_table(index="product_category", columns="time_bucket", values="revenue",
                          aggfunc="sum", observed=True, fill_value=0)
    pivot_pct = (pivot / pivot.sum() * 100).round(2)
    fig = px.imshow(pivot_pct, text_auto=True, aspect="auto",
                    title="Category Share (%) within each Time Bucket",
                    labels={"x": "Time Bucket", "y": "Product Category", "color": "Share %"})
    st.plotly_chart(fig, width="stretch")

# ---------------- Distributions ----------------
with tab4:
    c1, c2 = st.columns(2)
    cap = c1.slider("Revenue chart ko is value tak dikhayein", 10, 100, 20)
    fig = px.histogram(f[f["revenue"] <= cap], x="revenue", nbins=40,
                       title=f"Revenue Distribution (Revenue <= {cap})",
                       labels={"revenue": "Revenue"})
    c1.plotly_chart(fig, width="stretch")

    q = f["transaction_qty"].value_counts().sort_index().reset_index()
    q.columns = ["quantity", "transactions"]
    fig = px.bar(q, x="quantity", y="transactions", text="transactions", title="Quantity Distribution",
                 labels={"quantity": "Quantity per Transaction", "transactions": "Transactions"})
    fig.update_xaxes(type="category")
    c2.plotly_chart(fig, width="stretch")

    st.subheader("Revenue per Transaction: Summary")
    desc = f["revenue"].describe().round(3).to_frame("value")
    desc.loc["skewness"] = round(f["revenue"].skew(), 3)
    st.dataframe(desc, width="stretch")

# ---------------- Data ----------------
with tab5:
    st.write(f"{len(f):,} rows (filters ke baad)")
    st.dataframe(f.head(1000), width="stretch", hide_index=True)
    st.download_button("Filtered data download (CSV)", f.to_csv(index=False).encode("utf-8"),
                       file_name="filtered_coffee_data.csv", mime="text/csv")
