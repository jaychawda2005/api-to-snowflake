import streamlit as st
import pandas as pd
import plotly.express as px

from utils.snowflake_connector import fetch_data

# ==============================================================================
# Page Configuration
# ==============================================================================
st.set_page_config(
    page_title="E-Commerce Analytics",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🛒 E-Commerce Sales Dashboard")
st.markdown("Analytics derived from the **DATA_ENGINEERING_DB.ANALYTICS** dimensional models.")

# ==============================================================================
# Data Loading & Base Query
# ==============================================================================
# We fetch a wide, denormalized view connecting the Fact table to Dimensions
# Note: In production with millions of rows, we would construct dynamic SQL with WHERE clauses.
# For this portfolio scale (hundreds of rows), filtering via Pandas is highly responsive.

base_sql = """
    SELECT 
        f.cart_item_key,
        f.cart_id,
        f.unit_price,
        f.quantity,
        f.line_total,
        f.discount_percentage,
        f.discounted_line_total,
        p.title AS product_title,
        p.category AS product_category,
        p.brand AS product_brand,
        u.gender AS user_gender,
        u.address_state AS user_state,
        CASE 
            WHEN u.age < 25 THEN '18-24'
            WHEN u.age BETWEEN 25 AND 34 THEN '25-34'
            WHEN u.age BETWEEN 35 AND 44 THEN '35-44'
            WHEN u.age BETWEEN 45 AND 54 THEN '45-54'
            ELSE '55+' 
        END AS age_bracket
    FROM DATA_ENGINEERING_DB.ANALYTICS.fct_cart_items f
    JOIN DATA_ENGINEERING_DB.ANALYTICS.dim_product p ON f.product_id = p.product_id
    JOIN DATA_ENGINEERING_DB.ANALYTICS.dim_user u ON f.user_id = u.user_id
"""

@st.cache_data
def get_demo_data() -> pd.DataFrame:
    """Generate deterministic sample e-commerce data matching the Snowflake ANALYTICS schema."""
    import random
    rng = random.Random(42)
    products = [
        ("Essence Mascara Lash Princess", "beauty", "Essence", 9.99),
        ("Eyeshadow Palette with Mirror", "beauty", "Glamour Beauty", 19.99),
        ("Calvin Klein CK One", "fragrances", "Calvin Klein", 49.99),
        ("Chanel Coco Noir Eau De", "fragrances", "Chanel", 129.99),
        ("Annibale Colombo Bed", "furniture", "Annibale Colombo", 1899.99),
        ("Knoll Saarinen Executive Chair", "furniture", "Knoll", 499.99),
        ("Apple MacBook Pro 14 Inch", "laptops", "Apple", 1999.99),
        ("Asus Zenbook Pro Dual Screen", "laptops", "Asus", 1799.99),
        ("iPhone 13 Pro", "smartphones", "Apple", 1099.99),
        ("Samsung Galaxy S10", "smartphones", "Samsung", 699.99),
        ("Blue & Black Check Shirt", "mens-shirts", "Fashion Trends", 29.99),
        ("Gigabyte Aorus Men Tshirt", "mens-shirts", "Gigabyte", 24.99),
        ("Green Chili Pepper", "groceries", "Fresh Market", 0.99),
        ("Honey Jar", "groceries", "Nature Best", 6.99),
        ("Rolex Submariner Watch", "mens-watches", "Rolex", 13999.99),
    ]
    genders = ["female", "male"]
    states = ["CA", "NY", "TX", "FL", "WA", "IL", "MA", "CO"]
    age_brackets = ["18-24", "25-34", "35-44", "45-54", "55+"]

    rows = []
    item_key = 1
    for cart_id in range(1, 26):
        gender = rng.choice(genders)
        state = rng.choice(states)
        age = rng.choice(age_brackets)
        for _ in range(rng.randint(2, 4)):
            title, category, brand, price = rng.choice(products)
            qty = rng.randint(1, 3)
            discount = round(rng.uniform(3.0, 18.0), 2)
            line_total = round(price * qty, 2)
            discounted_total = round(line_total * (1 - discount / 100), 2)
            rows.append({
                "cart_item_key": f"demo_{item_key}",
                "cart_id": cart_id,
                "unit_price": price,
                "quantity": qty,
                "line_total": line_total,
                "discount_percentage": discount,
                "discounted_line_total": discounted_total,
                "product_title": title,
                "product_category": category,
                "product_brand": brand,
                "user_gender": gender,
                "user_state": state,
                "age_bracket": age,
            })
            item_key += 1
    return pd.DataFrame(rows)


with st.spinner("Loading analytics..."):
    df = fetch_data(base_sql)

if df is None or df.empty:
    st.info("ℹ️ **Demo Mode**: Displaying sample e-commerce data because no live Snowflake connection is configured.")
    df = get_demo_data()

# ==============================================================================
# Sidebar Filters
# ==============================================================================
st.sidebar.header("Filters")

# Categories
all_categories = sorted(df['product_category'].dropna().unique())
selected_categories = st.sidebar.multiselect(
    "Product Category", 
    options=all_categories,
    default=all_categories
)

# Demographics
all_genders = sorted(df['user_gender'].dropna().unique())
selected_genders = st.sidebar.multiselect(
    "Customer Gender",
    options=all_genders,
    default=all_genders
)

# Apply filters
filtered_df = df[
    (df['product_category'].isin(selected_categories)) &
    (df['user_gender'].isin(selected_genders))
]

if filtered_df.empty:
    st.warning("No data matches the selected filters.")
    st.stop()

# ==============================================================================
# KPI Cards
# ==============================================================================
st.markdown("### 📊 Key Performance Indicators")

total_revenue = filtered_df['discounted_line_total'].sum()
total_items = filtered_df['quantity'].sum()
total_carts = filtered_df['cart_id'].nunique()
avg_discount = filtered_df['discount_percentage'].mean()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Revenue", f"${total_revenue:,.2f}")
col2.metric("Total Items Sold", f"{total_items:,}")
col3.metric("Total Carts", f"{total_carts:,}")
col4.metric("Avg Discount %", f"{avg_discount:.1f}%")

st.divider()

# ==============================================================================
# Visualizations
# ==============================================================================

col_chart1, col_chart2 = st.columns(2)

with col_chart1:
    st.markdown("#### Revenue by Category")
    rev_by_cat = filtered_df.groupby('product_category')['discounted_line_total'].sum().reset_index()
    fig1 = px.bar(
        rev_by_cat.sort_values(by='discounted_line_total', ascending=True), 
        x='discounted_line_total', 
        y='product_category',
        orientation='h',
        labels={'discounted_line_total': 'Revenue ($)', 'product_category': 'Category'},
        color_discrete_sequence=['#1f77b4']
    )
    st.plotly_chart(fig1, use_container_width=True)

with col_chart2:
    st.markdown("#### Sales by Age Demographic")
    rev_by_age = filtered_df.groupby('age_bracket')['discounted_line_total'].sum().reset_index()
    fig2 = px.pie(
        rev_by_age, 
        names='age_bracket', 
        values='discounted_line_total',
        hole=0.4,
        color_discrete_sequence=px.colors.sequential.Teal
    )
    st.plotly_chart(fig2, use_container_width=True)


st.markdown("#### Top 10 Best-Selling Products")
top_products = filtered_df.groupby(['product_title', 'product_brand']).agg(
    Revenue=('discounted_line_total', 'sum'),
    Units_Sold=('quantity', 'sum')
).reset_index().sort_values(by='Revenue', ascending=False).head(10)

fig3 = px.bar(
    top_products,
    x='product_title',
    y='Revenue',
    color='Units_Sold',
    hover_data=['product_brand'],
    labels={'product_title': 'Product', 'Revenue': 'Revenue ($)'}
)
fig3.update_layout(xaxis_tickangle=-45)
st.plotly_chart(fig3, use_container_width=True)

# ==============================================================================
# Detailed Data Table
# ==============================================================================
st.divider()
st.markdown("### 📋 Detailed Line Item Data")

display_cols = [
    'cart_id', 'product_title', 'product_category', 
    'user_state', 'quantity', 'unit_price', 'discounted_line_total'
]

st.dataframe(
    filtered_df[display_cols].sort_values('discounted_line_total', ascending=False),
    use_container_width=True,
    hide_index=True
)
