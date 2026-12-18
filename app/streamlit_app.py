"""Demo interactiva end-to-end del proyecto Retail Intelligence (Streamlit)."""
from pathlib import Path
import joblib
import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "processed" / "retail.duckdb"
RFM_PATH = BASE_DIR / "data" / "processed" / "rfm_segments.csv"
MODEL_PATH = BASE_DIR / "models" / "delay_model.pkl"

st.set_page_config(
    page_title="Retail Intelligence — Olist Analytics",
    page_icon="📊",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp { background-color: #141126; color: #F8FAFC; }
    [data-testid="stMetric"] {
        background-color: #1D2035;
        border: 1px solid rgba(0, 229, 209, 0.35);
        border-radius: 12px;
        padding: 14px 18px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📊 Retail Intelligence — E-commerce Analytics End-to-End")
st.caption("Olist Brazilian E-Commerce (2016–2018) · DuckDB + Star Model + RFM + ML + NLP + Power BI HUD")


@st.cache_data(ttl=3600)
def query_duckdb(sql: str) -> pd.DataFrame:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = con.execute(sql).fetchdf()
    con.close()
    return df


@st.cache_data(ttl=3600)
def load_rfm() -> pd.DataFrame:
    return pd.read_csv(RFM_PATH)


@st.cache_resource
def load_delay_artifact():
    obj = joblib.load(MODEL_PATH)
    if isinstance(obj, dict) and "model" in obj:
        return obj["model"], float(obj.get("threshold", 0.5)), list(obj.get("features", []))
    features = list(getattr(obj, "feature_names_in_", []))
    return obj, 0.5, features


if not DB_PATH.exists():
    st.error(f"No se encontró la base DuckDB en `{DB_PATH}`. Ejecuta `src/load_data.py` y `src/build_star_model.py`.")
    st.stop()

# Filtros laterales
states_df = query_duckdb("SELECT DISTINCT customer_state FROM dim_customer ORDER BY 1")
years_df = query_duckdb("SELECT DISTINCT year FROM dim_date ORDER BY 1")
sel_years = st.sidebar.multiselect("Año", years_df["year"].tolist(), default=years_df["year"].tolist())
sel_states = st.sidebar.multiselect("Estado cliente", states_df["customer_state"].tolist())

where_clauses = ["f.order_status = 'delivered'"]
if sel_years:
    yrs = ",".join(str(int(y)) for y in sel_years)
    where_clauses.append(f"d.year IN ({yrs})")
if sel_states:
    sts = ",".join("'" + s.replace("'", "''") + "'" for s in sel_states)
    where_clauses.append(f"c.customer_state IN ({sts})")
WHERE_SQL = " AND ".join(where_clauses)

kpis = query_duckdb(f"""
    SELECT
        ROUND(SUM(i.total_value), 2) AS revenue,
        COUNT(DISTINCT f.order_id) AS orders,
        COUNT(DISTINCT c.customer_unique_id) AS customers,
        ROUND(SUM(i.total_value) / NULLIF(COUNT(DISTINCT f.order_id), 0), 2) AS avg_ticket
    FROM fact_orders f
    JOIN fact_order_items i ON f.order_id = i.order_id
    JOIN dim_customer c ON f.customer_key = c.customer_key
    JOIN dim_date d ON f.date_key = d.date_key
    WHERE {WHERE_SQL}
""").iloc[0]

sla = query_duckdb(f"""
    SELECT
        ROUND(100.0 * SUM(CASE WHEN f.is_late THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS late_pct,
        ROUND(AVG(f.delivery_days), 1) AS avg_days
    FROM fact_orders f
    JOIN dim_customer c ON f.customer_key = c.customer_key
    JOIN dim_date d ON f.date_key = d.date_key
    WHERE {WHERE_SQL}
""").iloc[0]

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Revenue (entregados)", f"R$ {kpis['revenue']/1e6:.2f}M")
c2.metric("Pedidos entregados", f"{int(kpis['orders']):,}")
c3.metric("Ticket medio", f"R$ {kpis['avg_ticket']:.2f}")
c4.metric("% Retraso", f"{sla['late_pct']:.2f}%")
c5.metric("Entrega promedio", f"{sla['avg_days']:.1f} días")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Resumen Ejecutivo",
    "Ventas y Categorías",
    "Logística y Retrasos",
    "Clientes (RFM)",
    "Reviews & Predictor ML",
])

with tab1:
    trend = query_duckdb(f"""
        SELECT d.year || '-' || LPAD(CAST(d.month AS VARCHAR), 2, '0') AS ym,
               SUM(i.total_value) AS revenue,
               COUNT(DISTINCT f.order_id) AS orders
        FROM fact_orders f
        JOIN fact_order_items i ON f.order_id = i.order_id
        JOIN dim_customer c ON f.customer_key = c.customer_key
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE {WHERE_SQL}
        GROUP BY 1 ORDER BY 1
    """)
    fig = px.area(trend, x="ym", y="revenue", title="Tendencia mensual de ingresos (R$)", template="plotly_dark", color_discrete_sequence=["#14F1D9"])
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    cats = query_duckdb(f"""
        SELECT COALESCE(p.product_category_name_english, 'other') AS category,
               ROUND(SUM(i.total_value), 2) AS revenue,
               COUNT(DISTINCT i.order_id) AS orders,
               ROUND(AVG(r.review_score), 2) AS avg_review
        FROM fact_order_items i
        JOIN fact_orders f ON i.order_id = f.order_id
        JOIN dim_customer c ON f.customer_key = c.customer_key
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_product p ON i.product_key = p.product_key
        LEFT JOIN fact_reviews r ON f.order_id = r.order_id
        WHERE {WHERE_SQL}
        GROUP BY 1 ORDER BY revenue DESC LIMIT 15
    """)
    fig2 = px.bar(cats.sort_values("revenue"), x="revenue", y="category", orientation="h", color="avg_review", color_continuous_scale="Tealgrn", title="Top 15 categorías por ingresos y review", template="plotly_dark")
    st.plotly_chart(fig2, use_container_width=True)
    st.dataframe(cats, use_container_width=True)

with tab3:
    delays = query_duckdb(f"""
        SELECT c.customer_state AS state,
               COUNT(*) AS orders,
               ROUND(100.0 * SUM(CASE WHEN f.is_late THEN 1 ELSE 0 END) / COUNT(*), 2) AS late_pct,
               ROUND(AVG(f.delivery_days), 1) AS avg_days
        FROM fact_orders f
        JOIN dim_customer c ON f.customer_key = c.customer_key
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE {WHERE_SQL}
        GROUP BY 1 HAVING COUNT(*) >= 50 ORDER BY late_pct DESC
    """)
    fig3 = px.bar(delays, x="state", y="late_pct", color="avg_days", color_continuous_scale="Sunsetdark", title="% de pedidos retrasados por estado (≥50 pedidos)", template="plotly_dark")
    st.plotly_chart(fig3, use_container_width=True)

with tab4:
    if RFM_PATH.exists():
        rfm = load_rfm()
        col_a, col_b = st.columns([2, 1])
        sample = rfm.sample(min(5000, len(rfm)), random_state=42)
        fig4 = px.scatter(sample, x="recency", y="monetary", color="segment_name", opacity=0.6, title="Segmentos RFM por customer_unique_id (muestra 5k)", template="plotly_dark")
        col_a.plotly_chart(fig4, use_container_width=True)
        prof = rfm.groupby("segment_name").agg(clientes=("customer_unique_id", "count"), recency=("recency", "mean"), frequency=("frequency", "mean"), monetary=("monetary", "mean"), revenue=("monetary", "sum")).reset_index()
        col_b.dataframe(prof, use_container_width=True)
    else:
        st.info("Ejecuta `notebooks/02_rfm_segmentation.ipynb` para generar `rfm_segments.csv`.")

with tab5:
    revs = query_duckdb(f"""
        SELECT r.review_score, COUNT(*) AS reviews
        FROM fact_reviews r
        JOIN fact_orders f ON r.order_id = f.order_id
        JOIN dim_customer c ON f.customer_key = c.customer_key
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE {WHERE_SQL}
        GROUP BY 1 ORDER BY 1
    """)
    fig5 = px.bar(revs, x="review_score", y="reviews", title="Distribución de review_score", template="plotly_dark", color_discrete_sequence=["#00E5D1"])
    st.plotly_chart(fig5, use_container_width=True)

    st.subheader("🔮 Predictor de Riesgo de Retraso (RandomForest Balanced)")
    if MODEL_PATH.exists():
        model, threshold, features = load_delay_artifact()
        st.caption(f"Umbral óptimo OOB F1: `{threshold:.3f}` · Features: `{len(features)}`")
        pc1, pc2, pc3, pc4 = st.columns(4)
        p_cstate = pc1.selectbox("Estado cliente", sorted(states_df["customer_state"].tolist()), index=0)
        p_sstate = pc2.selectbox("Estado vendedor", ["SP", "MG", "PR", "RJ", "SC", "RS"], index=0)
        p_price = pc3.number_input("Precio (R$)", min_value=5.0, value=120.0, step=10.0)
        p_freight = pc4.number_input("Flete (R$)", min_value=1.0, value=25.0, step=5.0)
        if st.button("Predecir probabilidad de retraso"):
            row = pd.DataFrame(0.0, index=[0], columns=features)
            for col, val in [("price", p_price), ("freight_value", p_freight), ("purchase_dow", 2), ("purchase_month", 6)]:
                if col in row.columns:
                    row.loc[0, col] = val
            for col in [f"customer_state_{p_cstate}", f"seller_state_{p_sstate}"]:
                if col in row.columns:
                    row.loc[0, col] = 1.0
            prob = float(model.predict_proba(row)[0, 1])
            label = "⚠️ Riesgo ALTO de retraso" if prob >= threshold else "✅ Baja probabilidad de retraso"
            st.info(f"{label} — Probabilidad estimada: **{prob*100:.1f}%** (umbral `{threshold*100:.1f}%`)")
    else:
        st.warning("No se encontró `models/delay_model.pkl`. Ejecuta `notebooks/03_delay_prediction.ipynb`.")
