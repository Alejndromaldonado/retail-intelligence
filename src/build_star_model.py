"""Construye el modelo estrella (dim_* y fact_*) en DuckDB a partir de las tablas raw."""
import duckdb
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "processed" / "retail.duckdb"

con = duckdb.connect(str(DB_PATH))

con.execute("""
CREATE OR REPLACE TABLE dim_customer AS
SELECT customer_id AS customer_key,
       customer_unique_id,
       customer_city,
       customer_state,
       customer_zip_code_prefix
FROM customers
""")

con.execute("""
CREATE OR REPLACE TABLE dim_product AS
SELECT p.product_id AS product_key,
       p.product_category_name,
       ct.product_category_name_english,
       p.product_weight_g,
       p.product_length_cm,
       p.product_height_cm,
       p.product_width_cm
FROM products p
LEFT JOIN category_translation ct
  ON p.product_category_name = ct.product_category_name
""")

con.execute("""
CREATE OR REPLACE TABLE dim_seller AS
SELECT seller_id AS seller_key,
       seller_city,
       seller_state
FROM sellers
""")

con.execute("""
CREATE OR REPLACE TABLE dim_geography AS
SELECT geolocation_zip_code_prefix AS geo_key,
       geolocation_zip_code_prefix AS zip_code_prefix,
       AVG(geolocation_lat) AS lat,
       AVG(geolocation_lng) AS lng,
       MAX(geolocation_city) AS city,
       MAX(geolocation_state) AS state
FROM geolocation
GROUP BY 1, 2
""")

con.execute("""
CREATE OR REPLACE TABLE dim_date AS
WITH bounds AS (
    SELECT MIN(order_purchase_timestamp)::DATE AS min_d,
           MAX(order_purchase_timestamp)::DATE AS max_d
    FROM orders
),
days AS (
    SELECT CAST(UNNEST(generate_series(min_d, max_d, INTERVAL 1 DAY)) AS DATE) AS d
    FROM bounds
)
SELECT
    CAST(strftime(d, '%Y%m%d') AS INT) AS date_key,
    d AS full_date,
    EXTRACT(YEAR FROM d) AS year,
    EXTRACT(MONTH FROM d) AS month,
    strftime(d, '%B') AS month_name,
    EXTRACT(QUARTER FROM d) AS quarter,
    EXTRACT(DOW FROM d) AS day_of_week,
    CASE WHEN EXTRACT(DOW FROM d) IN (0, 6) THEN TRUE ELSE FALSE END AS is_weekend
FROM days
""")

con.execute("""
CREATE OR REPLACE TABLE fact_orders AS
SELECT o.order_id,
       o.customer_id AS customer_key,
       CAST(strftime(o.order_purchase_timestamp::DATE, '%Y%m%d') AS INT) AS date_key,
       o.order_status,
       o.order_purchase_timestamp,
       o.order_approved_at,
       o.order_delivered_customer_date,
       o.order_estimated_delivery_date,
       CASE WHEN o.order_delivered_customer_date IS NOT NULL
            THEN DATE_DIFF('day', o.order_purchase_timestamp, o.order_delivered_customer_date)
            ELSE NULL END AS delivery_days,
       CASE WHEN o.order_delivered_customer_date IS NOT NULL
             AND o.order_delivered_customer_date > o.order_estimated_delivery_date
            THEN TRUE ELSE FALSE END AS is_late
FROM orders o
""")

con.execute("""
CREATE OR REPLACE TABLE fact_order_items AS
SELECT oi.order_item_id,
       oi.order_id,
       oi.product_id AS product_key,
       oi.seller_id AS seller_key,
       oi.price,
       oi.freight_value,
       oi.price + oi.freight_value AS total_value
FROM order_items oi
""")

con.execute("""
CREATE OR REPLACE TABLE fact_payments AS
SELECT payment_sequential AS payment_id,
       order_id,
       payment_type,
       payment_installments,
       payment_value
FROM order_payments
""")

con.execute("""
CREATE OR REPLACE TABLE fact_reviews AS
SELECT review_id,
       order_id,
       review_score,
       review_comment_title,
       review_comment_message,
       review_creation_date,
       review_answer_timestamp
FROM order_reviews
""")

# Resumen
for (t,) in con.execute("SHOW TABLES").fetchall():
    n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"[OK] {t}: {n} filas")

con.close()
print(f"Modelo estrella guardado en: {DB_PATH}")
