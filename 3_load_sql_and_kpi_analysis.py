"""
STEP 3: Load to SQL & Run KPI Analysis with Python
Uses SQLAlchemy + pandas — works with MySQL or PostgreSQL
"""

import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import os

# ─────────────────────────────────────────
# CONFIG — update with your credentials
# ─────────────────────────────────────────

DB_TYPE = "mysql"          # "mysql" or "postgresql"
DB_USER = "root"
DB_PASS = "yourpassword"
DB_HOST = "localhost"
DB_PORT = 3306             # 5432 for PostgreSQL
DB_NAME = "sales_analytics"
CSV_PATH = "sales_clean.csv"

# Build connection string
if DB_TYPE == "mysql":
    CONN_STR = f"mysql+pymysql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
else:
    CONN_STR = f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

engine = create_engine(CONN_STR, echo=False)


# ─────────────────────────────────────────
# LOAD CLEANED DATA INTO SQL
# ─────────────────────────────────────────

print("📤 Loading data into SQL...")
df = pd.read_csv(CSV_PATH, parse_dates=['order_date'])

df.to_sql('sales', con=engine, if_exists='replace', index=False,
          method='multi', chunksize=500)
print(f"✅ Loaded {len(df)} rows into '{DB_NAME}.sales'")


# ─────────────────────────────────────────
# HELPER
# ─────────────────────────────────────────

def query(sql):
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn)


# ─────────────────────────────────────────
# KPI 1 — TOTAL REVENUE SUMMARY
# ─────────────────────────────────────────

print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("KPI 1 — OVERALL SUMMARY")
summary = query("""
    SELECT
        COUNT(DISTINCT order_id)                                    AS total_orders,
        COUNT(DISTINCT customer_id)                                 AS unique_customers,
        SUM(quantity)                                               AS units_sold,
        ROUND(SUM(revenue), 2)                                      AS total_revenue,
        ROUND(SUM(profit), 2)                                       AS total_profit,
        ROUND(SUM(profit) / NULLIF(SUM(revenue), 0) * 100, 2)      AS profit_margin_pct,
        ROUND(AVG(revenue), 2)                                      AS avg_order_value
    FROM sales
""")
print(summary.T.to_string(header=False))


# ─────────────────────────────────────────
# KPI 2 — PROFIT MARGIN BY CATEGORY
# ─────────────────────────────────────────

print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("KPI 2 — PROFIT MARGIN BY CATEGORY")
margins = query("""
    SELECT category,
           ROUND(SUM(revenue), 2)                                   AS revenue,
           ROUND(SUM(profit), 2)                                    AS profit,
           ROUND(SUM(profit)/NULLIF(SUM(revenue),0)*100, 2)        AS margin_pct
    FROM sales GROUP BY category ORDER BY margin_pct DESC
""")
print(margins.to_string(index=False))


# ─────────────────────────────────────────
# KPI 3 — MONTHLY GROWTH
# ─────────────────────────────────────────

print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("KPI 3 — MONTHLY REVENUE & GROWTH")
monthly = query("""
    SELECT year, month, month_name,
           ROUND(SUM(revenue), 2) AS monthly_revenue,
           ROUND(SUM(profit), 2)  AS monthly_profit
    FROM sales GROUP BY year, month, month_name ORDER BY year, month
""")
monthly['prev_revenue']  = monthly['monthly_revenue'].shift(1)
monthly['mom_growth_pct'] = (
    (monthly['monthly_revenue'] - monthly['prev_revenue'])
    / monthly['prev_revenue'] * 100
).round(2)
print(monthly[['year','month','month_name','monthly_revenue','mom_growth_pct']].to_string(index=False))


# ─────────────────────────────────────────
# KPI 4 — TOP PRODUCTS
# ─────────────────────────────────────────

print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("KPI 4 — TOP 10 PRODUCTS BY REVENUE")
top_products = query("""
    SELECT product_name, category,
           SUM(quantity)                                            AS units,
           ROUND(SUM(revenue), 2)                                   AS revenue,
           ROUND(SUM(profit)/NULLIF(SUM(revenue),0)*100, 2)        AS margin_pct
    FROM sales GROUP BY product_name, category
    ORDER BY revenue DESC LIMIT 10
""")
print(top_products.to_string(index=False))


# ─────────────────────────────────────────
# KPI 5 — CUSTOMER SEGMENTATION
# ─────────────────────────────────────────

print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print("KPI 5 — CUSTOMER SEGMENTATION")
segments = query("""
    SELECT customer_segment,
           COUNT(DISTINCT customer_id)                              AS customers,
           COUNT(DISTINCT order_id)                                 AS orders,
           ROUND(SUM(revenue), 2)                                   AS revenue,
           ROUND(SUM(revenue)/COUNT(DISTINCT customer_id), 2)       AS rev_per_customer,
           ROUND(SUM(profit)/NULLIF(SUM(revenue),0)*100, 2)        AS margin_pct
    FROM sales GROUP BY customer_segment ORDER BY revenue DESC
""")
print(segments.to_string(index=False))


# ─────────────────────────────────────────
# VISUALIZATION (Power BI prep charts)
# ─────────────────────────────────────────

sns.set_theme(style='whitegrid', palette='muted')
fig, axes = plt.subplots(2, 3, figsize=(18, 10))
fig.suptitle('Sales Analytics Dashboard — KPI Overview', fontsize=16, fontweight='bold')

# Chart 1 — Monthly Revenue Trend
ax = axes[0, 0]
monthly['label'] = monthly['month_name'] + ' ' + monthly['year'].astype(str)
ax.plot(monthly['label'], monthly['monthly_revenue'], marker='o', color='steelblue', linewidth=2)
ax.set_title('Monthly Revenue Trend')
ax.set_xlabel('')
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'${x:,.0f}'))
ax.tick_params(axis='x', rotation=60, labelsize=7)

# Chart 2 — MoM Growth %
ax = axes[0, 1]
colors = ['green' if x >= 0 else 'red' for x in monthly['mom_growth_pct'].fillna(0)]
ax.bar(monthly['label'], monthly['mom_growth_pct'].fillna(0), color=colors)
ax.axhline(0, color='black', linewidth=0.8)
ax.set_title('Month-over-Month Growth %')
ax.tick_params(axis='x', rotation=60, labelsize=7)
ax.set_ylabel('%')

# Chart 3 — Revenue by Category
ax = axes[0, 2]
cat_rev = query("SELECT category, ROUND(SUM(revenue),2) AS revenue FROM sales GROUP BY category ORDER BY revenue DESC")
ax.bar(cat_rev['category'], cat_rev['revenue'], color=sns.color_palette('Set2'))
ax.set_title('Revenue by Category')
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'${x:,.0f}'))

# Chart 4 — Top 10 Products
ax = axes[1, 0]
ax.barh(top_products['product_name'][::-1], top_products['revenue'][::-1], color='cornflowerblue')
ax.set_title('Top 10 Products by Revenue')
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'${x:,.0f}'))

# Chart 5 — Customer Segment Revenue
ax = axes[1, 1]
ax.pie(segments['revenue'], labels=segments['customer_segment'],
       autopct='%1.1f%%', startangle=90, colors=sns.color_palette('pastel'))
ax.set_title('Revenue by Customer Segment')

# Chart 6 — Profit Margin by Segment
ax = axes[1, 2]
ax.bar(segments['customer_segment'], segments['margin_pct'], color=sns.color_palette('coolwarm'))
ax.set_title('Profit Margin % by Segment')
ax.set_ylabel('%')

plt.tight_layout()
plt.savefig('sales_dashboard_preview.png', dpi=150, bbox_inches='tight')
print("\n📊 Chart saved: sales_dashboard_preview.png")
plt.show()

print("\n✅ All KPIs computed. Ready for Power BI!")
