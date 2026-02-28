"""
STEP 1: Generate & Clean Sales Dataset
Sales Analytics Project - Data Generation & Cleaning
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import warnings
warnings.filterwarnings('ignore')

# ─────────────────────────────────────────
# 1. GENERATE SYNTHETIC SALES DATASET
# ─────────────────────────────────────────

np.random.seed(42)
random.seed(42)

NUM_RECORDS = 5000
START_DATE = datetime(2023, 1, 1)
END_DATE   = datetime(2024, 12, 31)

PRODUCTS = {
    'Laptop Pro':      {'category': 'Electronics', 'base_price': 1200, 'cost': 750},
    'Wireless Mouse':  {'category': 'Electronics', 'base_price': 35,   'cost': 12},
    'USB-C Hub':       {'category': 'Electronics', 'base_price': 55,   'cost': 20},
    'Desk Chair':      {'category': 'Furniture',   'base_price': 350,  'cost': 160},
    'Standing Desk':   {'category': 'Furniture',   'base_price': 600,  'cost': 280},
    'Notebook Pack':   {'category': 'Stationery',  'base_price': 18,   'cost': 5},
    'Pen Set':         {'category': 'Stationery',  'base_price': 12,   'cost': 3},
    'Monitor 27"':     {'category': 'Electronics', 'base_price': 450,  'cost': 220},
    'Webcam HD':       {'category': 'Electronics', 'base_price': 90,   'cost': 35},
    'Headphones':      {'category': 'Electronics', 'base_price': 180,  'cost': 70},
}

REGIONS    = ['North', 'South', 'East', 'West', 'Central']
CHANNELS   = ['Online', 'Retail', 'Wholesale', 'Direct']
SEGMENTS   = ['Enterprise', 'SMB', 'Consumer', 'Government']

CUSTOMER_IDS = [f'CUST_{str(i).zfill(4)}' for i in range(1, 501)]

# Map customers to segments (fixed for consistency)
CUSTOMER_SEGMENTS = {c: random.choice(SEGMENTS) for c in CUSTOMER_IDS}

def random_date(start, end):
    delta = end - start
    rand_days = random.randint(0, delta.days)
    return start + timedelta(days=rand_days)

rows = []
for i in range(NUM_RECORDS):
    product_name = random.choice(list(PRODUCTS.keys()))
    product_info = PRODUCTS[product_name]
    
    order_date   = random_date(START_DATE, END_DATE)
    quantity     = random.randint(1, 20)
    discount_pct = random.choice([0, 0, 0, 5, 10, 15, 20])  # weighted toward no discount
    unit_price   = round(product_info['base_price'] * random.uniform(0.95, 1.10), 2)
    unit_cost    = round(product_info['cost'] * random.uniform(0.95, 1.05), 2)
    
    revenue      = round(unit_price * quantity * (1 - discount_pct / 100), 2)
    cogs         = round(unit_cost * quantity, 2)
    profit       = round(revenue - cogs, 2)
    
    customer_id  = random.choice(CUSTOMER_IDS)
    
    # Inject ~3% dirty data for cleaning demo
    if random.random() < 0.03:
        revenue = None          # missing value
    if random.random() < 0.02:
        quantity = -quantity    # negative quantity (error)
    if random.random() < 0.01:
        unit_price = 0          # zero price (error)

    rows.append({
        'order_id':       f'ORD-{str(i+1).zfill(6)}',
        'order_date':     order_date.strftime('%Y-%m-%d'),
        'customer_id':    customer_id,
        'customer_segment': CUSTOMER_SEGMENTS[customer_id],
        'product_name':   product_name,
        'category':       product_info['category'],
        'region':         random.choice(REGIONS),
        'channel':        random.choice(CHANNELS),
        'quantity':       quantity,
        'unit_price':     unit_price,
        'unit_cost':      unit_cost,
        'discount_pct':   discount_pct,
        'revenue':        revenue,
        'cogs':           cogs,
        'profit':         profit,
    })

df_raw = pd.DataFrame(rows)
df_raw.to_csv('sales_raw.csv', index=False)
print(f"✅ Raw dataset created: {df_raw.shape[0]} rows × {df_raw.shape[1]} cols")
print(f"   Missing values:\n{df_raw.isnull().sum()[df_raw.isnull().sum() > 0]}")


# ─────────────────────────────────────────
# 2. DATA CLEANING
# ─────────────────────────────────────────

df = df_raw.copy()

print("\n🔧 Cleaning data...")

# 2a. Drop exact duplicates
before = len(df)
df.drop_duplicates(subset='order_id', inplace=True)
print(f"   Removed {before - len(df)} duplicate rows")

# 2b. Handle missing revenue — recalculate from components
mask_missing = df['revenue'].isnull()
df.loc[mask_missing, 'revenue'] = (
    df.loc[mask_missing, 'unit_price'] *
    df.loc[mask_missing, 'quantity'] *
    (1 - df.loc[mask_missing, 'discount_pct'] / 100)
).round(2)
print(f"   Imputed {mask_missing.sum()} missing revenue values")

# 2c. Remove rows with negative quantity (data entry errors)
before = len(df)
df = df[df['quantity'] > 0]
print(f"   Removed {before - len(df)} rows with negative quantity")

# 2d. Remove rows with zero unit_price
before = len(df)
df = df[df['unit_price'] > 0]
print(f"   Removed {before - len(df)} rows with zero unit_price")

# 2e. Recalculate profit after cleaning (ensure consistency)
df['profit'] = (df['revenue'] - df['cogs']).round(2)
df['profit_margin_pct'] = (df['profit'] / df['revenue'] * 100).round(2)

# 2f. Parse date and add time features
df['order_date'] = pd.to_datetime(df['order_date'])
df['year']       = df['order_date'].dt.year
df['month']      = df['order_date'].dt.month
df['month_name'] = df['order_date'].dt.strftime('%b')
df['quarter']    = df['order_date'].dt.quarter
df['week']       = df['order_date'].dt.isocalendar().week.astype(int)

# 2g. Validate data types
df['quantity']    = df['quantity'].astype(int)
df['revenue']     = df['revenue'].astype(float)
df['profit']      = df['profit'].astype(float)
df['unit_price']  = df['unit_price'].astype(float)
df['unit_cost']   = df['unit_cost'].astype(float)

# 2h. Final null check
assert df.isnull().sum().sum() == 0, "Still has nulls after cleaning!"

print(f"\n✅ Cleaned dataset: {df.shape[0]} rows × {df.shape[1]} cols")
print(df.dtypes)

df.to_csv('sales_clean.csv', index=False)
print("\n💾 Saved: sales_clean.csv")
print(df.head(3).to_string())
