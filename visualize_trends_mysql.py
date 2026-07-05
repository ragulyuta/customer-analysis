
import mysql.connector
import pandas as pd
import matplotlib.pyplot as plt

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "Mysql@123",
    "port": 3306,
    "database": "customer_analysis",
}

conn = mysql.connector.connect(**DB_CONFIG)

df_rev = pd.read_sql_query("""
    SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS month,
           SUM(oi.quantity * oi.unit_price) AS revenue
    FROM orders o JOIN order_items oi ON o.order_id = oi.order_id
    WHERE o.status = 'Completed'
    GROUP BY month ORDER BY month
""", conn)

plt.figure(figsize=(10, 5))
plt.plot(df_rev["month"], df_rev["revenue"], marker="o", color="#2E5EAA")
plt.xticks(rotation=45, ha="right", fontsize=8)
plt.title("Monthly Revenue Trend")
plt.ylabel("Revenue (₹)")
plt.tight_layout()
plt.savefig("chart_monthly_revenue.png", dpi=150)
plt.close()

df_rfm = pd.read_sql_query("""
    WITH rfm_base AS (
        SELECT c.customer_id,
            DATEDIFF('2026-01-01', MAX(o.order_date)) AS recency_days,
            COUNT(DISTINCT o.order_id) AS frequency,
            SUM(oi.quantity * oi.unit_price) AS monetary
        FROM customers c
        JOIN orders o ON c.customer_id = o.customer_id
        JOIN order_items oi ON o.order_id = oi.order_id
        WHERE o.status = 'Completed'
        GROUP BY c.customer_id
    ),
    rfm_scored AS (
        SELECT *,
            NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,
            NTILE(4) OVER (ORDER BY frequency ASC) AS f_score,
            NTILE(4) OVER (ORDER BY monetary ASC) AS m_score
        FROM rfm_base
    )
    SELECT customer_id, (r_score+f_score+m_score) AS rfm_total FROM rfm_scored
""", conn)

def segment(total):
    if total >= 10: return "Champions"
    if total >= 8: return "Loyal"
    if total >= 6: return "Potential Loyalist"
    if total >= 4: return "At Risk"
    return "Lost/Churned"

df_rfm["segment"] = df_rfm["rfm_total"].apply(segment)
seg_counts = df_rfm["segment"].value_counts()

plt.figure(figsize=(7, 5))
seg_counts.plot(kind="bar", color="#5DA271")
plt.title("Customer Segments (RFM)")
plt.ylabel("Number of Customers")
plt.xticks(rotation=30, ha="right")
plt.tight_layout()
plt.savefig("chart_rfm_segments.png", dpi=150)
plt.close()

df_repeat = pd.read_sql_query("""
    WITH order_counts AS (
        SELECT customer_id, COUNT(*) AS n_orders FROM orders WHERE status='Completed' GROUP BY customer_id
    )
    SELECT CASE WHEN n_orders=1 THEN 'One-time' ELSE 'Repeat' END AS type, COUNT(*) AS cnt
    FROM order_counts GROUP BY type
""", conn)

plt.figure(figsize=(5, 5))
plt.pie(df_repeat["cnt"], labels=df_repeat["type"], autopct="%1.1f%%",
        colors=["#E4A24B", "#2E5EAA"])
plt.title("Repeat vs One-Time Customers")
plt.tight_layout()
plt.savefig("chart_repeat_vs_onetime.png", dpi=150)
plt.close()

df_cat = pd.read_sql_query("""
    SELECT p.category, DATE_FORMAT(o.order_date, '%Y-%m') AS month,
           SUM(oi.quantity * oi.unit_price) AS revenue
    FROM order_items oi
    JOIN orders o ON oi.order_id = o.order_id
    JOIN products p ON oi.product_id = p.product_id
    WHERE o.status = 'Completed'
    GROUP BY p.category, month
""", conn)
pivot = df_cat.pivot(index="month", columns="category", values="revenue").fillna(0)

plt.figure(figsize=(11, 6))
for col in pivot.columns:
    plt.plot(pivot.index, pivot[col], label=col)
plt.xticks(rotation=45, ha="right", fontsize=7)
plt.legend(fontsize=8)
plt.title("Revenue Trend by Category")
plt.ylabel("Revenue (₹)")
plt.tight_layout()
plt.savefig("chart_category_trend.png", dpi=150)
plt.close()

conn.close()
print("Charts saved: chart_monthly_revenue.png, chart_rfm_segments.png,")
print("chart_repeat_vs_onetime.png, chart_category_trend.png")