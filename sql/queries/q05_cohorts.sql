-- q05_cohorts.sql
-- Cohortes de retención (por cliente único real en Olist)
WITH first_purchase AS (
    SELECT
        c.customer_unique_id,
        DATE_TRUNC('month', MIN(f.order_purchase_timestamp)) AS cohort_month
    FROM fact_orders f
    JOIN dim_customer c ON f.customer_key = c.customer_key
    WHERE f.order_status = 'delivered'
    GROUP BY 1
),
activity AS (
    SELECT
        c.customer_unique_id,
        DATE_TRUNC('month', f.order_purchase_timestamp) AS activity_month
    FROM fact_orders f
    JOIN dim_customer c ON f.customer_key = c.customer_key
    WHERE f.order_status = 'delivered'
)
SELECT
    fp.cohort_month,
    DATE_DIFF('month', fp.cohort_month, a.activity_month) AS month_number,
    COUNT(DISTINCT a.customer_unique_id) AS customers
FROM first_purchase fp
JOIN activity a ON fp.customer_unique_id = a.customer_unique_id
GROUP BY 1, 2
ORDER BY 1, 2;
