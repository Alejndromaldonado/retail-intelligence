"""Tests de calidad de datos del data warehouse DuckDB, RFM y exportación Power BI."""
import json
import os
from pathlib import Path
import duckdb
import joblib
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


def test_delay_model_artifact_and_inference():
    model_path = BASE_DIR / "models" / "delay_model.pkl"
    if not model_path.exists():
        return
    artifact = joblib.load(model_path)
    assert isinstance(artifact, dict), "delay_model.pkl debe ser un dict enriquecido"
    for key in ["model", "model_name", "threshold", "features", "metrics", "model_comparison", "decile_lift", "global_shap"]:
        assert key in artifact, f"Falta llave en delay_model.pkl: {key}"
    assert artifact["metrics"]["roc_auc"] >= 0.77, "ROC-AUC esperado >= 0.77"
    assert len(artifact["model_comparison"]) == 3, "Se esperan 3 modelos comparados"
    assert len(artifact["decile_lift"]) == 10, "Se esperan 10 deciles de lift"
    assert len(artifact["global_shap"]) >= 10, "Se esperan >= 10 features SHAP globales"

    X_dummy = pd.DataFrame(0.0, index=[0], columns=artifact["features"])
    prob = float(artifact["model"].predict_proba(X_dummy)[0, 1])
    assert 0.0 <= prob <= 1.0, f"Probabilidad fuera de rango [0, 1]: {prob}"


def test_powerbi_mobile_layout_files():
    pages_dir = BASE_DIR / "powerbi" / "Retail_Intelligence.Report" / "definition" / "pages"
    dax_dir = BASE_DIR / "powerbi" / "dax"
    expected_pages = ["p01resumen", "p02ventas", "p03logistica", "p04rfm", "p05reviews"]
    expected_mobile_visuals = ["v_hdr_left", "v_slicer_anio", "v_slicer_estado", "v_slicer_segmento", "v_hud_mobile"]
    excluded_visuals = ["v_hud_body", "v_hdr_right"]

    for i, page_id in enumerate(expected_pages, 1):
        dax_path = dax_dir / f"HUD_0{i}_Mobile.dax"
        assert dax_path.exists() and dax_path.stat().st_size > 0, f"Falta medida móvil: {dax_path}"
        vis_dir = pages_dir / page_id / "visuals"
        for vis in expected_mobile_visuals:
            m_path = vis_dir / vis / "mobile.json"
            assert m_path.exists(), f"Falta mobile.json: {m_path}"
            data = json.loads(m_path.read_text(encoding="utf-8"))
            pos = data["position"]
            assert pos["x"] >= 0 and pos["width"] > 0
            assert pos["x"] + pos["width"] <= 323, f"{m_path} excede ancho móvil 323px: {pos}"
        for vis in excluded_visuals:
            assert not (vis_dir / vis / "mobile.json").exists(), f"{vis} no debe tener mobile.json en {page_id}"
