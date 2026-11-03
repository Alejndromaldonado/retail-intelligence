"""Exporta las tablas del modelo estrella a CSV para Power BI (Opcion C del plan)."""
import duckdb
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "processed" / "retail.duckdb"
OUT_DIR = BASE_DIR / "data" / "processed" / "powerbi"
OUT_DIR.mkdir(parents=True, exist_ok=True)

tables = [
    "dim_date", "dim_customer", "dim_product", "dim_seller", "dim_geography",
    "fact_orders", "fact_order_items", "fact_payments", "fact_reviews",
]

con = duckdb.connect(str(DB_PATH))
for t in tables:
    out = OUT_DIR / f"{t}.csv"
    con.execute(f"COPY (SELECT * FROM {t}) TO '{out}' (HEADER, DELIMITER ',')")
    n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"[OK] {t} -> {out} ({n} filas)")
con.close()
print(f"Exportacion lista en: {OUT_DIR}")
PY