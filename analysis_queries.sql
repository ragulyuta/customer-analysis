USE customer_analysis;

-- 1.MONTHLY REVENUE TREND
SELECT
    DATE_FORMAT(o.order_date, '%Y-%m') AS month,
    ROUND(SUM(oi.quantity * oi.unit_price), 2) AS revenue,
    COUNT(DISTINCT o.order_id) AS num_orders,
    COUNT(DISTINCT o.customer_id) AS num_customers
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.status = 'Completed'
GROUP BY month
ORDER BY month;

-- 2. MONTH-OVER-MONTH GROWTH %
WITH monthly AS (
    SELECT
        DATE_FORMAT(o.order_date, '%Y-%m') AS month,
        SUM(oi.quantity * oi.unit_price) AS revenue
    FROM orders o
    JOIN order_items oi ON o.order_id = oi.order_id
    WHERE o.status = 'Completed'
    GROUP BY month
)
SELECT
    month,
    ROUND(revenue, 2) AS revenue,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY month))
        / LAG(revenue) OVER (ORDER BY month) * 100, 2
    ) AS mom_growth_pct
FROM monthly
ORDER BY month;

-- 3. RFM SEGMENTATION (Recency, Frequency, Monetary)
WITH rfm_base AS (
    SELECT
        c.customer_id,
        c.name,
        DATEDIFF('2026-01-01', MAX(o.order_date)) AS recency_days,
        COUNT(DISTINCT o.order_id) AS frequency,
        SUM(oi.quantity * oi.unit_price) AS monetary
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN order_items oi ON o.order_id = oi.order_id
    WHERE o.status = 'Completed'
    GROUP BY c.customer_id, c.name
),
rfm_scored AS (
    SELECT
        *,
        NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,   -- lower recency_days = better = higher score
        NTILE(4) OVER (ORDER BY frequency ASC) AS f_score,
        NTILE(4) OVER (ORDER BY monetary ASC) AS m_score
    FROM rfm_base
)
SELECT
    customer_id,
    name,
    recency_days,
    frequency,
    ROUND(monetary, 2) AS monetary,
    r_score, f_score, m_score,
    (r_score + f_score + m_score) AS rfm_total,
    CASE
        WHEN (r_score + f_score + m_score) >= 10 THEN 'Champions'
        WHEN (r_score + f_score + m_score) >= 8  THEN 'Loyal Customers'
        WHEN (r_score + f_score + m_score) >= 6  THEN 'Potential Loyalists'
        WHEN (r_score + f_score + m_score) >= 4  THEN 'At Risk'
        ELSE 'Lost / Churned'
    END AS segment
FROM rfm_scored
ORDER BY rfm_total DESC;

-- 4. CUSTOMER LIFETIME VALUE (CLV) — TOP 20 CUSTOMERS
SELECT
    c.customer_id,
    c.name,
    c.city,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(oi.quantity * oi.unit_price), 2) AS lifetime_value,
    ROUND(SUM(oi.quantity * oi.unit_price) / COUNT(DISTINCT o.order_id), 2) AS avg_order_value
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.status = 'Completed'
GROUP BY c.customer_id, c.name, c.city
ORDER BY lifetime_value DESC
LIMIT 20;

-- 5. REPEAT vs ONE-TIME CUSTOMERS
WITH order_counts AS (
    SELECT customer_id, COUNT(*) AS n_orders
    FROM orders
    WHERE status = 'Completed'
    GROUP BY customer_id
)
SELECT
    CASE WHEN n_orders = 1 THEN 'One-time' ELSE 'Repeat' END AS customer_type,
    COUNT(*) AS num_customers,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS pct_of_customers
FROM order_counts
GROUP BY customer_type;

-- 6. COHORT RETENTION ANALYSIS
WITH cohort AS (
    SELECT
        c.customer_id,
        DATE_FORMAT(c.signup_date, '%Y-%m') AS cohort_month,
        DATE_FORMAT(o.order_date, '%Y-%m') AS order_month,
        TIMESTAMPDIFF(MONTH, c.signup_date, o.order_date) AS month_number
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    WHERE o.status = 'Completed'
),
cohort_size AS (
    -- Cohort size = everyone who SIGNED UP that month (not just those who ordered in month 0)
    SELECT DATE_FORMAT(signup_date, '%Y-%m') AS cohort_month,
           COUNT(DISTINCT customer_id) AS num_customers
    FROM customers
    GROUP BY cohort_month
)
SELECT
    ch.cohort_month,
    ch.month_number,
    COUNT(DISTINCT ch.customer_id) AS active_customers,
    cs.num_customers AS cohort_size,
    ROUND(COUNT(DISTINCT ch.customer_id) * 100.0 / cs.num_customers, 2) AS retention_pct
FROM cohort ch
JOIN cohort_size cs ON ch.cohort_month = cs.cohort_month
GROUP BY ch.cohort_month, ch.month_number, cs.num_customers
ORDER BY ch.cohort_month, ch.month_number;

-- 7. CHURN ANALYSIS — customers with no order in last 180 days
SELECT
    c.customer_id,
    c.name,
    MAX(o.order_date) AS last_order_date,
    DATEDIFF('2026-01-01', MAX(o.order_date)) AS days_since_last_order,
    CASE
        WHEN DATEDIFF('2026-01-01', MAX(o.order_date)) > 180 THEN 'Churned'
        ELSE 'Active'
    END AS churn_status
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
WHERE o.status = 'Completed'
GROUP BY c.customer_id, c.name
ORDER BY days_since_last_order DESC;

-- 8. TOP PRODUCT CATEGORIES BY REVENUE & TREND OVER TIME
SELECT
    p.category,
    DATE_FORMAT(o.order_date, '%Y-%m') AS month,
    ROUND(SUM(oi.quantity * oi.unit_price), 2) AS revenue,
    SUM(oi.quantity) AS units_sold
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
JOIN products p ON oi.product_id = p.product_id
WHERE o.status = 'Completed'
GROUP BY p.category, month
ORDER BY month, revenue DESC;

-- 9. CITY-WISE CUSTOMER DISTRIBUTION & AVERAGE SPEND
SELECT
    c.city,
    COUNT(DISTINCT c.customer_id) AS num_customers,
    ROUND(SUM(oi.quantity * oi.unit_price), 2) AS total_revenue,
    ROUND(SUM(oi.quantity * oi.unit_price) / COUNT(DISTINCT c.customer_id), 2) AS avg_revenue_per_customer
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.status = 'Completed'
GROUP BY c.city
ORDER BY total_revenue DESC;

-- 10. ORDER CANCELLATION / RETURN RATE
SELECT
    status,
    COUNT(*) AS num_orders,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS pct_of_orders
FROM orders
GROUP BY status;