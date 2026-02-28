-- ═══════════════════════════════════════════════════════════════
-- STEP 2: SQL — Schema Creation + KPI Queries
-- Compatible with MySQL 8+ and PostgreSQL 14+
-- ═══════════════════════════════════════════════════════════════


-- ─────────────────────────────────────────
-- CREATE SCHEMA & TABLE
-- ─────────────────────────────────────────

CREATE DATABASE IF NOT EXISTS sales_analytics;
USE sales_analytics;   -- MySQL; for PostgreSQL: \c sales_analytics

DROP TABLE IF EXISTS sales;

CREATE TABLE sales (
    order_id           VARCHAR(20)    PRIMARY KEY,
    order_date         DATE           NOT NULL,
    customer_id        VARCHAR(20)    NOT NULL,
    customer_segment   VARCHAR(30)    NOT NULL,
    product_name       VARCHAR(60)    NOT NULL,
    category           VARCHAR(40)    NOT NULL,
    region             VARCHAR(20)    NOT NULL,
    channel            VARCHAR(20)    NOT NULL,
    quantity           INT            NOT NULL,
    unit_price         DECIMAL(10,2)  NOT NULL,
    unit_cost          DECIMAL(10,2)  NOT NULL,
    discount_pct       DECIMAL(5,2)   DEFAULT 0,
    revenue            DECIMAL(12,2)  NOT NULL,
    cogs               DECIMAL(12,2)  NOT NULL,
    profit             DECIMAL(12,2)  NOT NULL,
    profit_margin_pct  DECIMAL(6,2),
    year               SMALLINT,
    month              TINYINT,
    month_name         CHAR(3),
    quarter            TINYINT,
    week               TINYINT,
    INDEX idx_order_date (order_date),
    INDEX idx_customer   (customer_id),
    INDEX idx_product    (product_name),
    INDEX idx_region     (region),
    INDEX idx_segment    (customer_segment)
);


-- ─────────────────────────────────────────
-- LOAD DATA (MySQL example)
-- ─────────────────────────────────────────
-- MySQL:
--   LOAD DATA LOCAL INFILE 'sales_clean.csv'
--   INTO TABLE sales
--   FIELDS TERMINATED BY ',' ENCLOSED BY '"'
--   LINES TERMINATED BY '\n'
--   IGNORE 1 ROWS;

-- PostgreSQL:
--   \COPY sales FROM 'sales_clean.csv' CSV HEADER;


-- ═══════════════════════════════════════════════════════════════
-- KPI 1 — TOTAL REVENUE & PROFIT SUMMARY
-- ═══════════════════════════════════════════════════════════════

SELECT
    COUNT(DISTINCT order_id)                              AS total_orders,
    COUNT(DISTINCT customer_id)                           AS unique_customers,
    SUM(quantity)                                         AS units_sold,
    ROUND(SUM(revenue), 2)                                AS total_revenue,
    ROUND(SUM(cogs), 2)                                   AS total_cogs,
    ROUND(SUM(profit), 2)                                 AS total_profit,
    ROUND(SUM(profit) / NULLIF(SUM(revenue), 0) * 100, 2) AS overall_profit_margin_pct,
    ROUND(AVG(revenue), 2)                                AS avg_order_value
FROM sales;


-- ═══════════════════════════════════════════════════════════════
-- KPI 2 — PROFIT MARGIN BY CATEGORY & PRODUCT
-- ═══════════════════════════════════════════════════════════════

SELECT
    category,
    product_name,
    COUNT(*)                                               AS orders,
    SUM(quantity)                                          AS units_sold,
    ROUND(SUM(revenue), 2)                                 AS revenue,
    ROUND(SUM(profit), 2)                                  AS profit,
    ROUND(SUM(profit) / NULLIF(SUM(revenue), 0) * 100, 2) AS margin_pct
FROM sales
GROUP BY category, product_name
ORDER BY margin_pct DESC;


-- ═══════════════════════════════════════════════════════════════
-- KPI 3 — MONTHLY REVENUE & GROWTH RATE
-- ═══════════════════════════════════════════════════════════════

WITH monthly AS (
    SELECT
        year,
        month,
        month_name,
        ROUND(SUM(revenue), 2)  AS monthly_revenue,
        ROUND(SUM(profit), 2)   AS monthly_profit
    FROM sales
    GROUP BY year, month, month_name
),
with_growth AS (
    SELECT
        year,
        month,
        month_name,
        monthly_revenue,
        monthly_profit,
        LAG(monthly_revenue) OVER (ORDER BY year, month) AS prev_month_revenue,
        ROUND(
            (monthly_revenue - LAG(monthly_revenue) OVER (ORDER BY year, month))
            / NULLIF(LAG(monthly_revenue) OVER (ORDER BY year, month), 0) * 100,
        2) AS mom_growth_pct
    FROM monthly
)
SELECT * FROM with_growth
ORDER BY year, month;


-- ═══════════════════════════════════════════════════════════════
-- KPI 4 — TOP 10 PRODUCTS BY REVENUE
-- ═══════════════════════════════════════════════════════════════

SELECT
    product_name,
    category,
    COUNT(DISTINCT order_id)                               AS orders,
    SUM(quantity)                                          AS units_sold,
    ROUND(SUM(revenue), 2)                                 AS total_revenue,
    ROUND(SUM(profit), 2)                                  AS total_profit,
    ROUND(SUM(profit) / NULLIF(SUM(revenue), 0) * 100, 2) AS margin_pct,
    ROUND(AVG(discount_pct), 1)                            AS avg_discount_pct
FROM sales
GROUP BY product_name, category
ORDER BY total_revenue DESC
LIMIT 10;


-- ═══════════════════════════════════════════════════════════════
-- KPI 5 — CUSTOMER SEGMENTATION ANALYSIS
-- ═══════════════════════════════════════════════════════════════

-- 5a. Revenue & orders by segment
SELECT
    customer_segment,
    COUNT(DISTINCT customer_id)                            AS customers,
    COUNT(DISTINCT order_id)                               AS orders,
    ROUND(SUM(revenue), 2)                                 AS total_revenue,
    ROUND(AVG(revenue), 2)                                 AS avg_order_value,
    ROUND(SUM(profit), 2)                                  AS total_profit,
    ROUND(SUM(profit) / NULLIF(SUM(revenue), 0) * 100, 2) AS margin_pct,
    ROUND(SUM(revenue) / COUNT(DISTINCT customer_id), 2)   AS revenue_per_customer
FROM sales
GROUP BY customer_segment
ORDER BY total_revenue DESC;


-- 5b. RFM Segmentation (Recency, Frequency, Monetary)
WITH rfm_raw AS (
    SELECT
        customer_id,
        customer_segment,
        DATEDIFF((SELECT MAX(order_date) FROM sales), MAX(order_date)) AS recency_days,
        COUNT(DISTINCT order_id)                                        AS frequency,
        ROUND(SUM(revenue), 2)                                          AS monetary
    FROM sales
    GROUP BY customer_id, customer_segment
),
rfm_scored AS (
    SELECT *,
        NTILE(4) OVER (ORDER BY recency_days ASC)  AS r_score,   -- lower recency = better
        NTILE(4) OVER (ORDER BY frequency DESC)    AS f_score,
        NTILE(4) OVER (ORDER BY monetary DESC)     AS m_score
    FROM rfm_raw
)
SELECT
    customer_id,
    customer_segment,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    (r_score + f_score + m_score)                                 AS rfm_total,
    CASE
        WHEN (r_score + f_score + m_score) >= 10 THEN 'Champion'
        WHEN (r_score + f_score + m_score) >= 8  THEN 'Loyal'
        WHEN (r_score + f_score + m_score) >= 6  THEN 'Potential'
        WHEN r_score >= 3                         THEN 'Recent'
        ELSE                                           'At Risk'
    END AS rfm_label
FROM rfm_scored
ORDER BY rfm_total DESC;


-- ═══════════════════════════════════════════════════════════════
-- BONUS — REGIONAL PERFORMANCE
-- ═══════════════════════════════════════════════════════════════

SELECT
    region,
    channel,
    COUNT(DISTINCT order_id)                               AS orders,
    ROUND(SUM(revenue), 2)                                 AS revenue,
    ROUND(SUM(profit), 2)                                  AS profit,
    ROUND(SUM(profit) / NULLIF(SUM(revenue), 0) * 100, 2) AS margin_pct
FROM sales
GROUP BY region, channel
ORDER BY region, revenue DESC;


-- ═══════════════════════════════════════════════════════════════
-- BONUS — QUARTERLY TREND
-- ═══════════════════════════════════════════════════════════════

SELECT
    year,
    quarter,
    ROUND(SUM(revenue), 2)                                 AS revenue,
    ROUND(SUM(profit), 2)                                  AS profit,
    ROUND(SUM(profit) / NULLIF(SUM(revenue), 0) * 100, 2) AS margin_pct,
    COUNT(DISTINCT customer_id)                            AS active_customers
FROM sales
GROUP BY year, quarter
ORDER BY year, quarter;
