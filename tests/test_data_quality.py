"""Tests de calidad de datos del data warehouse DuckDB, RFM y exportación Power BI."""
import os
from pathlib import Path
import duckdb
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "processed" / "retail.duckdb"
RFM_PATH = BASE_DIR / "data" / "processed" / "rfm_segments.csv"
PBI_DIR = BASE_DIR / "data" / "processed" / "powerbi"

EXPECTED_STAR_TABLES = [
    "dim_date", "dim_customer", "dim_product", "dim_seller", "dim_geography",
    "fact_orders", "fact_order_items", "fact_payments", "fact_reviews",
]


def test_orders_not_empty():
    if not DB_PATH.exists():
        return
    con = duckdb.connect(str(DB_PATH), read_only=True)
    n = con.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    con.close()
    assert n > 0, "La tabla orders está vacía"


def test_no_null_order_id():
    if not DB_PATH.exists():
        return
    con = duckdb.connect(str(DB_PATH), read_only=True)
    n = con.execute("SELECT COUNT(*) FROM orders WHERE order_id IS NULL").fetchone()[0]
    con.close()
    assert n == 0, "Hay order_id nulos"


def test_star_model_tables_populated():
    if not DB_PATH.exists():
        return
    con = duckdb.connect(str(DB_PATH), read_only=True)
    for t in EXPECTED_STAR_TABLES:
        n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        assert n > 0, f"La tabla estrella {t} está vacía"
    con.close()


def test_rfm_unique_customers_and_segments():
    if not RFM_PATH.exists():
        return
    rfm = pd.read_csv(RFM_PATH)
    assert "customer_unique_id" in rfm.columns, "RFM debe agruparse por customer_unique_id"
    assert rfm["customer_unique_id"].is_unique, "customer_unique_id duplicado en RFM"
    assert rfm["frequency"].max() > 1, "frequency debe reflejar recompras reales (>1)"
    assert rfm["segment_name"].nunique() == 4, "Se esperan 4 segmentos RFM"


def test_powerbi_csv_exports_exist():
    if not PBI_DIR.exists():
        return
    expected = EXPECTED_STAR_TABLES + ["rfm_segments"]
    for name in expected:
        csv_path = PBI_DIR / f"{name}.csv"
        assert csv_path.exists() and csv_path.stat().st_size > 0, f"Falta o vacío: {csv_path}"
