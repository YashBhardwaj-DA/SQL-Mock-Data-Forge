import streamlit as st
import pandas as pd
import numpy as np
from faker import Faker
import random

# --- Page Config ---
st.set_page_config(page_title="SQL Mock Data Forge", layout="wide", page_icon="🛠️")
fake = Faker('en_IN')

# --- Session State for Dynamic Columns ---
if 'schema' not in st.session_state:
    st.session_state.schema = []

# --- Helper Functions for Messiness ---
def apply_messiness(df, null_pct, dirty_str_pct):
    # 1. Inject Nulls (Missing Data)
    if null_pct > 0:
        num_missing = int((null_pct / 100) * df.size)
        for _ in range(num_missing):
            r, c = random.randint(0, len(df)-1), random.randint(0, len(df.columns)-1)
            df.iat[r, c] = np.nan
            
    # 2. Inject Dirty Strings (TRIM/UPPER/LOWER tester)
    if dirty_str_pct > 0:
        str_cols = df.select_dtypes(include=['object']).columns
        if len(str_cols) > 0:
            num_dirty = int((dirty_str_pct / 100) * (len(df) * len(str_cols)))
            for _ in range(num_dirty):
                r = random.randint(0, len(df)-1)
                c = random.choice(str_cols)
                val = df.iat[r, df.columns.get_loc(c)]
                if pd.notna(val) and isinstance(val, str):
                    choice = random.choice(["pad", "lower", "upper"])
                    if choice == "pad": df.iat[r, df.columns.get_loc(c)] = f"   {val}  "
                    elif choice == "lower": df.iat[r, df.columns.get_loc(c)] = val.lower()
                    elif choice == "upper": df.iat[r, df.columns.get_loc(c)] = val.upper()
    return df

def apply_duplicates(df, dupe_pct):
    # 3. Inject Exact Duplicates (Window Function/DISTINCT tester)
    if dupe_pct > 0:
        num_dupes = int((dupe_pct / 100) * len(df))
        if num_dupes > 0:
            dupes = df.sample(n=num_dupes, replace=True)
            df = pd.concat([df, dupes], ignore_index=True)
            # Shuffle rows to hide the duplicates randomly
            df = df.sample(frac=1).reset_index(drop=True)
    return df

# --- UI Header ---
st.title("🛠️ The Ultimate SQL Mock Data Forge")
st.markdown("Generate custom, highly realistic, and **intentionally messy** datasets to master SQL Data Cleaning and JOINs.")

# --- Practice Instructions Expander ---
with st.expander("💡 SQL Practice Guide & Challenges (Click to expand)"):
    st.markdown("""
    **How to use this tool:**
    1. Generate your dataset using the settings below.
    2. Download the CSV(s) and import them into your favorite SQL environment (MySQL, PostgreSQL, SQL Server, etc.).
    3. **Test your skills with these real-world interview challenges:**
    
    * 🕵️‍♂️ **The NULL Hunt:** Write a query to count how many rows have missing data in specific columns using `IS NULL`.
    * 🧼 **The Scrub Down:** Find the intentionally dirty strings. Standardize them using `TRIM()`, `LOWER()`, and `INITCAP()`.
    * 👯 **The Clone Wars:** We injected exact duplicate rows. Write a Window Function using `ROW_NUMBER() OVER(PARTITION BY...)` to identify and remove them.
    * 🔗 **The Grand Join (E-Commerce Mode):** Write an `INNER JOIN` connecting Customers, Orders, and Products to calculate the Total Lifetime Value (LTV) of each customer.
    """)

st.markdown("---")

# --- SIDEBAR ---
st.sidebar.header("⚙️ App Settings")
mode = st.sidebar.radio("Generation Mode", ["Single Custom Table", "E-Commerce Database (3 Linked Tables)"])

st.sidebar.markdown("---")
st.sidebar.header("🧹 Messiness Controls")
null_pct = st.sidebar.slider("Blanks / Nulls (%)", 0, 50, 5, help="Tests IS NULL / COALESCE handling")
dirty_str_pct = st.sidebar.slider("Dirty Strings (%)", 0, 50, 10, help="Tests TRIM(), LOWER(), UPPER()")
dupe_pct = st.sidebar.slider("Duplicate Rows (%)", 0, 50, 5, help="Tests DISTINCT and Window Functions (ROW_NUMBER)")

# --- MAIN AREA ---
if mode == "Single Custom Table":
    st.subheader("1. Build Your Table Schema")
    col1, col2, col3 = st.columns([2, 2, 1])
    
    col_name = col1.text_input("Column Name", placeholder="e.g., employee_id, email...")
    data_types = ["ID (Random Number)", "Full Name", "Email Address", "Phone Number", "Job Title", "City", "Date (Past year)", "Amount (Random Float)"]
    col_type = col2.selectbox("Data Type", data_types)
    
    if col3.button("➕ Add Column", use_container_width=True):
        if col_name: st.session_state.schema.append({"name": col_name, "type": col_type})
        else: st.error("Enter a column name!")

    if st.session_state.schema:
        schema_text = ", ".join([f"**{col['name']}**" for col in st.session_state.schema])
        st.info(f"Current Schema: {schema_text}")
        if st.button("🗑️ Clear Schema"):
            st.session_state.schema = []
            st.rerun()

    num_rows = st.number_input("Number of Rows", min_value=10, max_value=50000, value=1000, step=100)

    if st.button("🚀 Generate Custom Data", type="primary"):
        if not st.session_state.schema:
            st.warning("Add columns first!")
        else:
            with st.spinner("Forging data..."):
                data = []
                for _ in range(num_rows):
                    row = {}
                    for col in st.session_state.schema:
                        if col['type'] == "ID (Random Number)": row[col['name']] = random.randint(1000, 99999)
                        elif col['type'] == "Full Name": row[col['name']] = fake.name()
                        elif col['type'] == "Email Address": row[col['name']] = fake.email()
                        elif col['type'] == "Phone Number": row[col['name']] = fake.phone_number()
                        elif col['type'] == "Job Title": row[col['name']] = fake.job()
                        elif col['type'] == "City": row[col['name']] = fake.city()
                        elif col['type'] == "Date (Past year)": row[col['name']] = fake.date_between(start_date="-1y", end_date="today")
                        elif col['type'] == "Amount (Random Float)": row[col['name']] = round(random.uniform(10.0, 5000.0), 2)
                    data.append(row)
                
                df = pd.DataFrame(data)
                df = apply_messiness(df, null_pct, dirty_str_pct)
                df = apply_duplicates(df, dupe_pct)
                
                st.dataframe(df, use_container_width=True)
                st.download_button("⬇️ Download CSV", df.to_csv(index=False).encode('utf-8'), "custom_mock_data.csv", "text/csv")

elif mode == "E-Commerce Database (3 Linked Tables)":
    st.subheader("E-Commerce Relational Database Generator")
    st.markdown("Generates 3 connected tables (`Customers`, `Products`, `Orders`) with Primary/Foreign Keys mapped for JOIN practice.")
    
    num_cust = st.number_input("Number of Customers", 10, 10000, 100)
    
    if st.button("🚀 Generate Database", type="primary"):
        with st.spinner("Forging relational tables..."):
            # 1. Customers Table
            cust_data = [{"customer_id": i, "name": fake.name(), "city": fake.city(), "signup_date": fake.date_between(start_date="-2y", end_date="today")} for i in range(101, 101+num_cust)]
            df_customers = apply_duplicates(apply_messiness(pd.DataFrame(cust_data), null_pct, dirty_str_pct), dupe_pct)
            
            # 2. Products Table (Keep clean)
            prod_data = [{"product_id": i, "product_name": fake.word().capitalize() + " " + fake.word().capitalize(), "price": round(random.uniform(50.0, 1000.0), 2)} for i in range(201, 221)]
            df_products = pd.DataFrame(prod_data) 
            
            # 3. Orders Table (Foreign Keys mapping)
            order_data = [{"order_id": fake.uuid4()[:8], "customer_id": random.choice(range(101, 101+num_cust)), "product_id": random.choice(range(201, 221)), "quantity": random.randint(1, 5), "order_date": fake.date_between(start_date="-1y", end_date="today")} for _ in range(num_cust * 3)]
            df_orders = apply_duplicates(apply_messiness(pd.DataFrame(order_data), null_pct, 0), dupe_pct) 

            t1, t2, t3 = st.tabs(["Customers", "Products", "Orders"])
            with t1:
                st.dataframe(df_customers, use_container_width=True)
                st.download_button("⬇️ Download Customers", df_customers.to_csv(index=False).encode('utf-8'), "customers.csv", "text/csv")
            with t2:
                st.dataframe(df_products, use_container_width=True)
                st.download_button("⬇️ Download Products", df_products.to_csv(index=False).encode('utf-8'), "products.csv", "text/csv")
            with t3:
                st.dataframe(df_orders, use_container_width=True)
                st.download_button("⬇️ Download Orders", df_orders.to_csv(index=False).encode('utf-8'), "orders.csv", "text/csv")
