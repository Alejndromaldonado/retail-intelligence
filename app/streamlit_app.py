"""Demo interactiva Dark HUD end-to-end — Retail Intelligence (Olist E-Commerce)."""
import sys
from pathlib import Path

import duckdb
import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import shap
import streamlit as st
from xgboost import DMatrix

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))

from features import (
    BRAZIL_STATE_FALLBACK,
    STATE_TO_REGION,
    format_feature_label_es,
    haversine_km,
    prepare_feature_matrix,
)

DB_PATH = BASE_DIR / "data" / "processed" / "retail.duckdb"
RFM_PATH = BASE_DIR / "data" / "processed" / "rfm_segments.csv"
MODEL_PATH = BASE_DIR / "models" / "delay_model.pkl"
PBI_LIVE_URL = "https://app.powerbi.com/view?r=eyJrIjoiMzdjODE0NjUtYWMyNC00YzAxLWEyMmYtOTAwNWIxN2E2YTQ0IiwidCI6IjZjYTM0YWUxLTQ2NmYtNDRiYy1hN2FhLTBhYzVhNzhjNjFiMSIsImMiOjR9"

# Paleta Dark HUD (alineada con Power BI y Figma)
BG_MAIN = "#141126"
BG_CARD = "#1D2035"
BG_INNER = "#181A2E"
BORDER_HUD = "rgba(0, 229, 209, 0.34)"
GRID_HUD = "#2A2F4D"
CYAN = "#14F1D9"
CYAN_ALT = "#22D3EE"
BLUE = "#3B82F6"
PURPLE = "#8B5CF6"
AMBER = "#F59E0B"
RED = "#EF4444"
TXT_LIGHT = "#F8FAFC"
TXT_MUTED = "#909DBE"

st.set_page_config(
    page_title="Retail Intelligence — Olist HUD Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    f"""
    <style>
    .stApp {{
        background-color: {BG_MAIN};
        color: {TXT_LIGHT};
        font-family: 'Segoe UI', Inter, -apple-system, sans-serif;
    }}
    header[data-testid="stHeader"] {{
        background-color: {BG_MAIN};
    }}
    section[data-testid="stSidebar"] {{
        background-color: {BG_INNER};
        border-right: 1px solid rgba(34, 89, 107, 0.55);
    }}
    section[data-testid="stSidebar"] * {{
        color: {TXT_LIGHT};
    }}
    .hud-banner {{
        background: linear-gradient(135deg, #1D2035 0%, #181A2E 100%);
        border: 1px solid {BORDER_HUD};
        border-radius: 14px;
        padding: 18px 24px;
        margin-bottom: 18px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.28);
    }}
    .hud-banner-left {{
        display: flex;
        align-items: center;
        gap: 16px;
    }}
    .hud-accent-bar {{
        width: 5px;
        height: 48px;
        border-radius: 4px;
        background: linear-gradient(180deg, {CYAN} 0%, #2563EB 100%);
        flex-shrink: 0;
    }}
    .hud-title {{
        font-size: 1.55rem;
        font-weight: 800;
        letter-spacing: 0.6px;
        color: {TXT_LIGHT};
        margin: 0;
        line-height: 1.2;
    }}
    .hud-subtitle {{
        font-size: 0.88rem;
        color: {TXT_MUTED};
        margin: 3px 0 0 0;
    }}
    .hud-pill {{
        display: inline-block;
        padding: 6px 14px;
        border-radius: 999px;
        background: rgba(0, 229, 209, 0.12);
        border: 1px solid rgba(0, 229, 209, 0.5);
        color: {CYAN};
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.4px;
        white-space: nowrap;
    }}
    .kpi-card {{
        background: {BG_CARD};
        border: 1px solid {BORDER_HUD};
        border-radius: 12px;
        padding: 14px 14px;
        display: flex;
        gap: 10px;
        align-items: stretch;
        height: 100%;
        min-height: 118px;
        overflow: hidden;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.22);
    }}
    .kpi-stripe {{
        width: 4px;
        border-radius: 3px;
        background: linear-gradient(180deg, {CYAN} 0%, #2563EB 100%);
        flex-shrink: 0;
    }}
    .kpi-stripe.warn {{
        background: linear-gradient(180deg, {AMBER} 0%, {RED} 100%);
    }}
    .kpi-body {{
        flex: 1;
        min-width: 0;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }}
    .kpi-top {{
        display: flex;
        flex-wrap: nowrap;
        justify-content: space-between;
        align-items: center;
        gap: 6px;
        margin-bottom: 6px;
    }}
    .kpi-label {{
        font-size: 0.69rem;
        font-weight: 700;
        letter-spacing: 0.4px;
        color: {TXT_MUTED};
        text-transform: uppercase;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }}
    .kpi-badge {{
        font-size: 0.65rem;
        font-weight: 700;
        padding: 2px 7px;
        border-radius: 999px;
        background: rgba(0, 229, 209, 0.14);
        border: 1px solid rgba(0, 229, 209, 0.4);
        color: {CYAN};
        white-space: nowrap;
        flex-shrink: 0;
    }}
    .kpi-badge.warn {{
        background: rgba(239, 68, 68, 0.14);
        border: 1px solid rgba(239, 68, 68, 0.45);
        color: #F87171;
    }}
    .kpi-value {{
        font-size: 1.52rem;
        font-weight: 800;
        color: {TXT_LIGHT};
        line-height: 1.15;
        white-space: nowrap;
    }}
    .kpi-sub {{
        font-size: 0.74rem;
        color: {TXT_MUTED};
        margin-top: 6px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }}
    .hud-box {{
        background: {BG_CARD};
        border: 1px solid {BORDER_HUD};
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 12px;
    }}
    .hud-box-inner {{
        background: {BG_INNER};
        border: 1px solid rgba(34, 89, 107, 0.65);
        border-radius: 10px;
        padding: 14px 16px;
        height: 100%;
    }}
    .hud-step-num {{
        display: inline-block;
        width: 24px;
        height: 24px;
        line-height: 24px;
        text-align: center;
        border-radius: 50%;
        background: rgba(20, 241, 217, 0.18);
        border: 1px solid {CYAN};
        color: {CYAN};
        font-size: 0.78rem;
        font-weight: 800;
        margin-right: 6px;
    }}
    .stTabs [data-baseweb="tab-list"] {{
        gap: 8px;
        background-color: {BG_INNER};
        padding: 6px;
        border-radius: 12px;
        border: 1px solid rgba(34, 89, 107, 0.45);
    }}
    .stTabs [data-baseweb="tab"] {{
        color: {TXT_MUTED};
        font-weight: 600;
        border-radius: 8px;
        padding: 8px 16px;
        background: transparent;
    }}
    .stTabs [aria-selected="true"] {{
        background-color: {BG_CARD} !important;
        color: {CYAN} !important;
        border: 1px solid rgba(0, 229, 209, 0.45) !important;
    }}
    .stButton > button {{
        background-color: {BG_INNER};
        color: {TXT_LIGHT};
        border: 1px solid rgba(0, 229, 209, 0.45);
        border-radius: 8px;
        font-weight: 600;
    }}
    .stButton > button:hover {{
        border-color: {CYAN};
        color: {CYAN};
        background-color: #212542;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


def render_kpi_card(label: str, value: str, sub: str, badge: str = "", warn: bool = False) -> str:
    stripe_cls = "kpi-stripe warn" if warn else "kpi-stripe"
    badge_cls = "kpi-badge warn" if warn else "kpi-badge"
    badge_html = f'<span class="{badge_cls}">{badge}</span>' if badge else ""
    return (
        f'<div class="kpi-card">'
        f'<div class="{stripe_cls}"></div>'
        f'<div class="kpi-body">'
        f'<div class="kpi-top"><span class="kpi-label">{label}</span>{badge_html}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'<div class="kpi-sub">{sub}</div>'
        f'</div></div>'
    )


def apply_hud_fig(fig: go.Figure, height: int = 380, title: str | None = None) -> go.Figure:
    layout_kwargs = dict(
        template="plotly_dark",
        height=height,
        paper_bgcolor=BG_CARD,
        plot_bgcolor=BG_CARD,
        font=dict(color="#E2E8F0", family="Segoe UI, Inter, sans-serif", size=12),
        margin=dict(l=44, r=24, t=54 if title else 34, b=42),
        hoverlabel=dict(bgcolor=BG_MAIN, bordercolor=CYAN, font=dict(color=TXT_LIGHT, size=12)),
        xaxis=dict(gridcolor=GRID_HUD, zerolinecolor=GRID_HUD),
        yaxis=dict(gridcolor=GRID_HUD, zerolinecolor=GRID_HUD),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#CBD5E1")),
    )
    if title:
        layout_kwargs["title"] = dict(
            text=title,
            font=dict(color=TXT_LIGHT, size=14, family="Segoe UI, Inter, sans-serif"),
            x=0.02,
        )
    fig.update_layout(**layout_kwargs)
    return fig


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
    if not MODEL_PATH.exists():
        return None
    obj = joblib.load(MODEL_PATH)
    if isinstance(obj, dict) and "model" in obj:
        return obj
    return None


@st.cache_resource
def get_shap_explainer(_artifact):
    if _artifact is None:
        return None
    if "XGBoost" in _artifact.get("model_name", ""):
        return _artifact["model"].get_booster()
    return shap.TreeExplainer(_artifact["model"])


def compute_single_prediction(artifact: dict, inputs: dict):
    """Calcula probabilidad calibrada y contribuciones exactas SHAP para 1 pedido."""
    state_coords = artifact.get("state_coords", BRAZIL_STATE_FALLBACK)
    c_state = inputs["customer_state"]
    s_state = inputs["seller_state"]
    c_lat, c_lng = state_coords.get(c_state, BRAZIL_STATE_FALLBACK["SP"])
    s_lat, s_lng = state_coords.get(s_state, BRAZIL_STATE_FALLBACK["SP"])
    dist_km = float(np.clip(haversine_km(c_lat, c_lng, s_lat, s_lng), 0.0, 5000.0))

    est_days = float(inputs["estimated_days"])
    price = float(inputs["total_price"])
    freight = float(inputs["total_freight"])
    weight_g = float(inputs["total_weight_g"])
    volume_cm3 = float(inputs["total_volume_cm3"])
    month = int(inputs["purchase_month"])
    dow = int(inputs["purchase_dow"])

    route_key = f"{s_state}->{c_state}"
    route_rate = float(artifact.get("route_late_rate", {}).get(route_key, artifact.get("base_rate", 0.081)))

    raw = pd.DataFrame([{
        "distance_km": dist_km,
        "same_state": int(c_state == s_state),
        "same_region": int(STATE_TO_REGION.get(c_state) == STATE_TO_REGION.get(s_state)),
        "estimated_days": est_days,
        "shipping_limit_days": max(2.0, min(14.0, round(est_days * 0.35, 1))),
        "approval_hours": float(inputs["approval_hours"]),
        "km_per_est_day": dist_km / max(est_days, 1.0),
        "freight_per_km": freight / max(dist_km, 10.0),
        "items_in_order": int(inputs["items_in_order"]),
        "total_price": price,
        "total_freight": freight,
        "freight_ratio": freight / max(price, 1.0),
        "total_weight_g": weight_g,
        "total_volume_cm3": volume_cm3,
        "freight_per_kg": freight / max(weight_g / 1000.0, 0.1),
        "purchase_month": month,
        "month_sin": np.sin(2.0 * np.pi * month / 12.0),
        "month_cos": np.cos(2.0 * np.pi * month / 12.0),
        "purchase_dow": dow,
        "purchase_hour": int(inputs["purchase_hour"]),
        "is_weekend": int(dow >= 5),
        "route_late_rate": route_rate,
        "customer_region": STATE_TO_REGION.get(c_state, "Sudeste"),
        "seller_region": STATE_TO_REGION.get(s_state, "Sudeste"),
        "product_category": inputs["product_category"],
    }])

    feature_cols = artifact["features"]
    X_row = prepare_feature_matrix(
        raw, feature_columns=feature_cols, top_categories=artifact.get("top_categories")
    )
    model = artifact["model"]
    prob = float(model.predict_proba(X_row)[0, 1])

    # Explicación SHAP exacta (log-odds)
    explainer = get_shap_explainer(artifact)
    if "XGBoost" in artifact.get("model_name", ""):
        contribs = explainer.predict(DMatrix(X_row, feature_names=feature_cols), pred_contribs=True)
        sv = contribs[0, :-1]
        base_val = float(contribs[0, -1])
    else:
        sv_raw = explainer.shap_values(X_row.astype(float), check_additivity=False)
        if isinstance(sv_raw, list):
            sv = sv_raw[1][0]
            base_val = float(explainer.expected_value[1])
        elif getattr(sv_raw, "ndim", 2) == 3:
            sv = sv_raw[0, :, 1]
            base_val = float(explainer.expected_value[1])
        else:
            sv = sv_raw[0]
            base_val = float(explainer.expected_value)

    labels_es = artifact.get("feature_labels_es", {})
    drivers = []
    for i, col in enumerate(feature_cols):
        val = float(X_row.iloc[0, i])
        # Omitir dummies en 0 para que la explicación sea 100% relevante al pedido actual
        if (col.startswith("customer_region_") or col.startswith("seller_region_") or col.startswith("product_category_")) and val == 0.0:
            continue
        drivers.append({
            "feature": col,
            "label": labels_es.get(col, format_feature_label_es(col)),
            "shap": float(sv[i]),
            "abs_shap": abs(float(sv[i])),
            "value": val,
        })
    drivers_df = pd.DataFrame(drivers).sort_values("abs_shap", ascending=False).head(8)
    return prob, dist_km, route_rate, drivers_df, base_val


if not DB_PATH.exists():
    st.error(f"No se encontró la base DuckDB en `{DB_PATH}`. Ejecuta `src/load_data.py` y `src/build_star_model.py`.")
    st.stop()

artifact = load_delay_artifact()
rfm_df = load_rfm() if RFM_PATH.exists() else pd.DataFrame()

# Sidebar — 3 filtros sincronizados (Año, Estado, Segmento RFM)
st.sidebar.markdown(
    f"""
    <div style="padding:10px 12px;border-radius:10px;background:{BG_CARD};border:1px solid {BORDER_HUD};margin-bottom:14px;">
        <div style="font-size:0.78rem;font-weight:800;letter-spacing:0.6px;color:{CYAN};">FILTROS GLOBALES</div>
        <div style="font-size:0.72rem;color:{TXT_MUTED};margin-top:2px;">Sincronizados en los 5 módulos de datos</div>
    </div>
    """,
    unsafe_allow_html=True,
)

states_df = query_duckdb("SELECT DISTINCT customer_state FROM dim_customer ORDER BY 1")
years_df = query_duckdb("SELECT DISTINCT year FROM dim_date ORDER BY 1")
all_years = years_df["year"].tolist()
all_states = states_df["customer_state"].tolist()
all_segments = sorted(rfm_df["segment_name"].unique().tolist()) if len(rfm_df) else []

sel_years = st.sidebar.multiselect("📅 Año", all_years, default=all_years)
sel_states = st.sidebar.multiselect("📍 Estado cliente", all_states, placeholder="Todos los estados")
sel_segments = (
    st.sidebar.multiselect("👥 Segmento RFM", all_segments, placeholder="Todos los segmentos")
    if all_segments
    else []
)

if artifact:
    m = artifact["metrics"]
    st.sidebar.markdown("---")
    st.sidebar.markdown(
        f"""
        <div style="padding:12px;border-radius:10px;background:{BG_CARD};border:1px solid rgba(59,130,246,0.45);">
            <div style="font-size:0.7rem;font-weight:700;color:{TXT_MUTED};letter-spacing:0.4px;">MOTOR PREDICTIVO ACTIVO</div>
            <div style="font-size:0.95rem;font-weight:800;color:{TXT_LIGHT};margin-top:2px;">{artifact['model_name']}</div>
            <div style="font-size:0.78rem;color:{CYAN};margin-top:6px;">
                ROC-AUC: <b>{m['roc_auc']:.4f}</b> &nbsp;·&nbsp; Lift 20%: <b>{m['top20_lift']:.2f}×</b>
            </div>
            <div style="font-size:0.72rem;color:{TXT_MUTED};margin-top:4px;">
                {artifact['n_train'] + artifact['n_test']:,} pedidos únicos · {len(artifact['features'])} features
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.sidebar.markdown("---")
st.sidebar.link_button("🚀 Abrir Tablero Power BI Live", PBI_LIVE_URL, use_container_width=True)

# Construir SQL dinámico (incluyendo Segmento RFM)
where_clauses = ["f.order_status = 'delivered'"]
if sel_years:
    yrs = ",".join(str(int(y)) for y in sel_years)
    where_clauses.append(f"d.year IN ({yrs})")
if sel_states:
    sts = ",".join("'" + s.replace("'", "''") + "'" for s in sel_states)
    where_clauses.append(f"c.customer_state IN ({sts})")

rfm_join = ""
if sel_segments and RFM_PATH.exists():
    rfm_csv_sql = str(RFM_PATH).replace("\\", "/")
    rfm_join = f"JOIN read_csv_auto('{rfm_csv_sql}') seg ON c.customer_unique_id = seg.customer_unique_id"
    segs = ",".join("'" + s.replace("'", "''") + "'" for s in sel_segments)
    where_clauses.append(f"seg.segment_name IN ({segs})")

WHERE_SQL = " AND ".join(where_clauses)

# Header Banner HUD
active_filter_txt = (
    f"Años: {', '.join(map(str, sel_years)) if sel_years else 'Todos'} · "
    f"Estados: {len(sel_states) if sel_states else '27 UFs'} · "
    f"RFM: {', '.join(sel_segments) if sel_segments else 'Todos'}"
)
st.markdown(
    f"""
    <div class="hud-banner">
        <div class="hud-banner-left">
            <div class="hud-accent-bar"></div>
            <div>
                <div class="hud-title">RETAIL INTELLIGENCE — OLIST HUD</div>
                <div class="hud-subtitle">Analítica ejecutiva + Predicción de retrasos pre-envío con explicabilidad SHAP · {active_filter_txt}</div>
            </div>
        </div>
        <div class="hud-pill">● STREAMLIT · DARK HUD</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# KPIs principales (5 tarjetas sin truncamiento)
kpis = query_duckdb(f"""
    SELECT
        COALESCE(SUM(i.total_value), 0) AS revenue,
        COUNT(DISTINCT f.order_id) AS orders,
        COUNT(DISTINCT c.customer_unique_id) AS customers,
        COALESCE(SUM(i.total_value) / NULLIF(COUNT(DISTINCT f.order_id), 0), 0) AS avg_ticket
    FROM fact_orders f
    JOIN fact_order_items i ON f.order_id = i.order_id
    JOIN dim_customer c ON f.customer_key = c.customer_key
    JOIN dim_date d ON f.date_key = d.date_key
    {rfm_join}
    WHERE {WHERE_SQL}
""").iloc[0]

sla = query_duckdb(f"""
    SELECT
        COALESCE(100.0 * SUM(CASE WHEN f.is_late THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 0) AS late_pct,
        COALESCE(AVG(f.delivery_days), 0) AS avg_days,
        COALESCE(AVG(DATEDIFF('day', f.order_purchase_timestamp, f.order_estimated_delivery_date)), 0) AS est_days
    FROM fact_orders f
    JOIN dim_customer c ON f.customer_key = c.customer_key
    JOIN dim_date d ON f.date_key = d.date_key
    {rfm_join}
    WHERE {WHERE_SQL}
""").iloc[0]

rev_score = query_duckdb(f"""
    SELECT COALESCE(AVG(r.review_score), 0) AS avg_score
    FROM fact_reviews r
    JOIN fact_orders f ON r.order_id = f.order_id
    JOIN dim_customer c ON f.customer_key = c.customer_key
    JOIN dim_date d ON f.date_key = d.date_key
    {rfm_join}
    WHERE {WHERE_SQL}
""").iloc[0]["avg_score"]

kc1, kc2, kc3, kc4, kc5 = st.columns(5)
kc1.markdown(render_kpi_card("Ingresos", f"R$ {kpis['revenue']/1e6:.2f}M", f"Ticket: R$ {kpis['avg_ticket']:.2f}", f"{kpis['orders']/1000:.1f}k"), unsafe_allow_html=True)
kc2.markdown(render_kpi_card("Clientes", f"{int(kpis['customers']):,}", "Clientes únicos", "Activos"), unsafe_allow_html=True)
kc3.markdown(render_kpi_card("A Tiempo", f"{100.0 - sla['late_pct']:.1f}%", f"{sla['late_pct']:.1f}% con retraso", "SLA", warn=sla["late_pct"] >= 10), unsafe_allow_html=True)
kc4.markdown(render_kpi_card("Entrega", f"{sla['avg_days']:.1f} días", f"Promesa: {sla['est_days']:.1f} días", "Días"), unsafe_allow_html=True)
kc5.markdown(render_kpi_card("Calificación", f"{rev_score:.2f} ★", "Escala 1 a 5 estrellas", "★"), unsafe_allow_html=True)

st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📊 Resumen",
    "🛒 Ventas",
    "🚚 Logística",
    "👥 Clientes RFM",
    "⭐ Reviews",
    "🔮 Predictor ML",
])

# ======================== TAB 1: RESUMEN EJECUTIVO ========================
with tab1:
    c_l, c_r = st.columns([1.65, 1])
    with c_l:
        trend = query_duckdb(f"""
            SELECT d.year || '-' || LPAD(CAST(d.month AS VARCHAR), 2, '0') AS ym,
                   SUM(i.total_value) AS revenue,
                   COUNT(DISTINCT f.order_id) AS orders
            FROM fact_orders f
            JOIN fact_order_items i ON f.order_id = i.order_id
            JOIN dim_customer c ON f.customer_key = c.customer_key
            JOIN dim_date d ON f.date_key = d.date_key
            {rfm_join}
            WHERE {WHERE_SQL}
            GROUP BY 1 ORDER BY 1
        """)
        fig_t = go.Figure()
        fig_t.add_trace(go.Scatter(
            x=trend["ym"], y=trend["revenue"], name="Ingresos (R$)",
            mode="lines+markers", line=dict(color=CYAN, width=2.5),
            fill="tozeroy", fillcolor="rgba(20, 241, 217, 0.14)",
        ))
        fig_t.add_trace(go.Bar(
            x=trend["ym"], y=trend["orders"], name="Pedidos",
            yaxis="y2", marker_color="rgba(59, 130, 246, 0.35)",
        ))
        apply_hud_fig(fig_t, height=390, title="Ingresos y pedidos mensuales")
        fig_t.update_layout(
            margin=dict(l=44, r=44, t=72, b=42),
            yaxis=dict(title="Ingresos (R$)", gridcolor=GRID_HUD),
            yaxis2=dict(title="Pedidos", overlaying="y", side="right", showgrid=False, color=BLUE),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig_t, use_container_width=True)

    with c_r:
        pay = query_duckdb(f"""
            SELECT fp.payment_type, SUM(fp.payment_value) AS total
            FROM fact_payments fp
            JOIN fact_orders f ON fp.order_id = f.order_id
            JOIN dim_customer c ON f.customer_key = c.customer_key
            JOIN dim_date d ON f.date_key = d.date_key
            {rfm_join}
            WHERE {WHERE_SQL}
            GROUP BY 1 ORDER BY 2 DESC
        """)
        fig_p = px.pie(
            pay, names="payment_type", values="total", hole=0.58,
            color_discrete_sequence=[CYAN, BLUE, PURPLE, AMBER, RED],
        )
        fig_p.update_traces(textposition="inside", textinfo="percent", insidetextorientation="horizontal")
        apply_hud_fig(fig_p, height=390, title="Distribución por medio de pago")
        fig_p.update_layout(
            showlegend=True,
            legend=dict(orientation="v", yanchor="middle", y=0.5, xanchor="left", x=1.02),
            margin=dict(l=16, r=100, t=58, b=24),
        )
        st.plotly_chart(fig_p, use_container_width=True)

    b_l, b_r = st.columns([1.2, 1])
    with b_l:
        top_st = query_duckdb(f"""
            SELECT c.customer_state AS state,
                   ROUND(SUM(i.total_value), 2) AS revenue,
                   COUNT(DISTINCT f.order_id) AS orders
            FROM fact_orders f
            JOIN fact_order_items i ON f.order_id = i.order_id
            JOIN dim_customer c ON f.customer_key = c.customer_key
            JOIN dim_date d ON f.date_key = d.date_key
            {rfm_join}
            WHERE {WHERE_SQL}
            GROUP BY 1 ORDER BY 2 DESC LIMIT 8
        """)
        fig_st = px.bar(
            top_st, x="state", y="revenue", color="orders",
            color_continuous_scale=[[0, BLUE], [1, CYAN]],
            labels={"state": "Estado", "revenue": "Ingresos (R$)", "orders": "Pedidos"},
        )
        apply_hud_fig(fig_st, height=330, title="Top 8 estados por facturación")
        st.plotly_chart(fig_st, use_container_width=True)

    with b_r:
        top6_c = query_duckdb(f"""
            SELECT COALESCE(p.product_category_name_english, 'other') AS category,
                   ROUND(SUM(i.total_value), 2) AS revenue
            FROM fact_order_items i
            JOIN fact_orders f ON i.order_id = f.order_id
            JOIN dim_customer c ON f.customer_key = c.customer_key
            JOIN dim_date d ON f.date_key = d.date_key
            JOIN dim_product p ON i.product_key = p.product_key
            {rfm_join}
            WHERE {WHERE_SQL}
            GROUP BY 1 ORDER BY 2 DESC LIMIT 6
        """)
        fig_c6 = px.bar(
            top6_c.sort_values("revenue"), x="revenue", y="category", orientation="h",
            color_discrete_sequence=[CYAN_ALT],
            labels={"revenue": "Ingresos (R$)", "category": ""},
        )
        apply_hud_fig(fig_c6, height=330, title="Top 6 categorías líderes")
        st.plotly_chart(fig_c6, use_container_width=True)

# ======================== TAB 2: VENTAS Y CATEGORÍAS ========================
with tab2:
    cats = query_duckdb(f"""
        SELECT COALESCE(p.product_category_name_english, 'other') AS category,
               ROUND(SUM(i.total_value), 2) AS revenue,
               ROUND(SUM(i.price), 2) AS product_rev,
               ROUND(SUM(i.freight_value), 2) AS freight_rev,
               COUNT(DISTINCT i.order_id) AS orders,
               ROUND(AVG(r.review_score), 2) AS avg_review
        FROM fact_order_items i
        JOIN fact_orders f ON i.order_id = f.order_id
        JOIN dim_customer c ON f.customer_key = c.customer_key
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_product p ON i.product_key = p.product_key
        LEFT JOIN fact_reviews r ON f.order_id = r.order_id
        {rfm_join}
        WHERE {WHERE_SQL}
        GROUP BY 1 ORDER BY revenue DESC LIMIT 15
    """)
    v_l, v_r = st.columns([1.5, 1])
    with v_l:
        fig_cat = px.bar(
            cats.sort_values("revenue"), x="revenue", y="category", orientation="h",
            color="avg_review",
            color_continuous_scale=[[0, AMBER], [0.5, BLUE], [1, CYAN]],
            labels={"revenue": "Ingresos (R$)", "category": "", "avg_review": "Estrellas"},
        )
        apply_hud_fig(fig_cat, height=460, title="Top 15 categorías por ingresos y calificación media")
        st.plotly_chart(fig_cat, use_container_width=True)

    with v_r:
        ins = query_duckdb(f"""
            SELECT CASE
                WHEN fp.payment_installments <= 1 THEN '1 cuota'
                WHEN fp.payment_installments <= 3 THEN '2–3 cuotas'
                WHEN fp.payment_installments <= 6 THEN '4–6 cuotas'
                WHEN fp.payment_installments <= 10 THEN '7–10 cuotas'
                ELSE '11+ cuotas'
            END AS bucket,
            COUNT(*) AS pagos
            FROM fact_payments fp
            JOIN fact_orders f ON fp.order_id = f.order_id
            JOIN dim_customer c ON f.customer_key = c.customer_key
            JOIN dim_date d ON f.date_key = d.date_key
            {rfm_join}
            WHERE {WHERE_SQL}
            GROUP BY 1
        """)
        order_b = ["1 cuota", "2–3 cuotas", "4–6 cuotas", "7–10 cuotas", "11+ cuotas"]
        ins["bucket"] = pd.Categorical(ins["bucket"], categories=order_b, ordered=True)
        ins = ins.sort_values("bucket")
        fig_ins = px.bar(
            ins, x="bucket", y="pagos", color="bucket",
            color_discrete_sequence=[CYAN, CYAN_ALT, BLUE, PURPLE, AMBER],
            labels={"bucket": "Cuotas", "pagos": "Transacciones"},
        )
        apply_hud_fig(fig_ins, height=230, title="Preferencia de financiación en cuotas")
        fig_ins.update_layout(showlegend=False)
        st.plotly_chart(fig_ins, use_container_width=True)

        pf_df = pd.DataFrame({
            "Componente": ["Productos", "Flete"],
            "Valor": [float(cats["product_rev"].sum()), float(cats["freight_rev"].sum())],
        })
        fig_pf = px.pie(pf_df, names="Componente", values="Valor", hole=0.6, color_discrete_sequence=[CYAN, PURPLE])
        apply_hud_fig(fig_pf, height=220, title="Composición producto vs flete (Top 15)")
        st.plotly_chart(fig_pf, use_container_width=True)

    st.dataframe(
        cats.rename(columns={
            "category": "Categoría", "revenue": "Ingresos (R$)",
            "product_rev": "Producto (R$)", "freight_rev": "Flete (R$)",
            "orders": "Pedidos", "avg_review": "Calificación ★",
        }),
        use_container_width=True,
        hide_index=True,
    )

# ======================== TAB 3: LOGÍSTICA Y ENTREGAS ========================
with tab3:
    min_ord = 1 if sel_states else 50
    delays = query_duckdb(f"""
        SELECT c.customer_state AS state,
               COUNT(*) AS orders,
               ROUND(100.0 * SUM(CASE WHEN f.is_late THEN 1 ELSE 0 END) / COUNT(*), 2) AS late_pct,
               ROUND(AVG(f.delivery_days), 1) AS avg_days
        FROM fact_orders f
        JOIN dim_customer c ON f.customer_key = c.customer_key
        JOIN dim_date d ON f.date_key = d.date_key
        {rfm_join}
        WHERE {WHERE_SQL}
        GROUP BY 1 HAVING COUNT(*) >= {min_ord} ORDER BY late_pct DESC
    """)
    l1, l2 = st.columns([1.4, 1])
    with l1:
        fig_d = px.bar(
            delays, x="state", y="late_pct", color="avg_days",
            color_continuous_scale=[[0, CYAN], [0.5, AMBER], [1, RED]],
            labels={"state": "Estado destino", "late_pct": "% Retraso", "avg_days": "Días prom."},
        )
        fig_d.add_hline(y=float(sla["late_pct"]), line_dash="dash", line_color=CYAN, annotation_text=f"Media: {sla['late_pct']:.1f}%")
        fig_d.add_hline(y=10.0, line_dash="dot", line_color=RED, annotation_text="Techo SLA 10%")
        apply_hud_fig(fig_d, height=390, title="Tasa de retraso por estado vs media y techo SLA 10%")
        st.plotly_chart(fig_d, use_container_width=True)

    with l2:
        dist = query_duckdb(f"""
            SELECT CASE
                WHEN f.delivery_days <= 5 THEN '0–5 d'
                WHEN f.delivery_days <= 10 THEN '6–10 d'
                WHEN f.delivery_days <= 15 THEN '11–15 d'
                WHEN f.delivery_days <= 20 THEN '16–20 d'
                WHEN f.delivery_days <= 30 THEN '21–30 d'
                ELSE '30+ d'
            END AS rango, COUNT(*) AS pedidos
            FROM fact_orders f
            JOIN dim_customer c ON f.customer_key = c.customer_key
            JOIN dim_date d ON f.date_key = d.date_key
            {rfm_join}
            WHERE {WHERE_SQL} AND f.delivery_days IS NOT NULL
            GROUP BY 1
        """)
        ord_r = ["0–5 d", "6–10 d", "11–15 d", "16–20 d", "21–30 d", "30+ d"]
        dist["rango"] = pd.Categorical(dist["rango"], categories=ord_r, ordered=True)
        dist = dist.sort_values("rango")
        fig_dist = px.bar(
            dist, x="rango", y="pedidos", color="rango",
            color_discrete_sequence=[CYAN, CYAN_ALT, BLUE, PURPLE, AMBER, RED],
        )
        apply_hud_fig(fig_dist, height=390, title="Distribución de tiempos reales de entrega")
        fig_dist.update_layout(showlegend=False)
        st.plotly_chart(fig_dist, use_container_width=True)

    mo_late = query_duckdb(f"""
        SELECT d.year || '-' || LPAD(CAST(d.month AS VARCHAR), 2, '0') AS ym,
               ROUND(100.0 * SUM(CASE WHEN f.is_late THEN 1 ELSE 0 END) / COUNT(*), 2) AS late_pct,
               COUNT(*) AS orders
        FROM fact_orders f
        JOIN dim_customer c ON f.customer_key = c.customer_key
        JOIN dim_date d ON f.date_key = d.date_key
        {rfm_join}
        WHERE {WHERE_SQL}
        GROUP BY 1 ORDER BY 1
    """)
    fig_ml = px.area(mo_late, x="ym", y="late_pct", markers=True, color_discrete_sequence=[AMBER])
    fig_ml.add_hline(y=10.0, line_dash="dash", line_color=RED, annotation_text="SLA objetivo 10%")
    apply_hud_fig(fig_ml, height=290, title="Evolución mensual de pedidos retrasados (%)")
    st.plotly_chart(fig_ml, use_container_width=True)

# ======================== TAB 4: CLIENTES RFM ========================
with tab4:
    if len(rfm_df):
        rfm_view = rfm_df[rfm_df["segment_name"].isin(sel_segments)] if sel_segments else rfm_df
        prof = rfm_view.groupby("segment_name", as_index=False).agg(
            clientes=("customer_unique_id", "count"),
            recency=("recency", "mean"),
            frequency=("frequency", "mean"),
            monetary=("monetary", "mean"),
            revenue=("monetary", "sum"),
        )
        prof["pct_clientes"] = 100.0 * prof["clientes"] / max(prof["clientes"].sum(), 1)
        prof["pct_ingresos"] = 100.0 * prof["revenue"] / max(prof["revenue"].sum(), 1)

        r1, r2 = st.columns([1.2, 1])
        with r1:
            fig_comp = go.Figure()
            fig_comp.add_trace(go.Bar(name="% Ingresos", x=prof["segment_name"], y=prof["pct_ingresos"], marker_color=CYAN))
            fig_comp.add_trace(go.Bar(name="% Clientes", x=prof["segment_name"], y=prof["pct_clientes"], marker_color=PURPLE))
            apply_hud_fig(fig_comp, height=370, title="Concentración: % Ingresos vs % Clientes por segmento")
            fig_comp.update_layout(barmode="group", yaxis_title="Porcentaje (%)")
            st.plotly_chart(fig_comp, use_container_width=True)

        with r2:
            sample = rfm_view.sample(min(4000, len(rfm_view)), random_state=42)
            fig_sc = px.scatter(
                sample, x="recency", y="monetary", color="segment_name", opacity=0.62,
                log_y=True,
                color_discrete_map={"Champions": CYAN, "Loyal": BLUE, "Promising": PURPLE, "At Risk / Lost": RED},
                labels={"recency": "Días desde última compra", "monetary": "Gasto total (R$, log)"},
            )
            apply_hud_fig(fig_sc, height=370, title="Mapa Recencia vs Valor (muestra 4k)")
            st.plotly_chart(fig_sc, use_container_width=True)

        # Tarjetas de acción CRM
        st.markdown("#### 🎯 Playbook de Acciones CRM por Segmento")
        crm_cols = st.columns(4)
        crm_meta = [
            ("Champions", CYAN, "Programa VIP, acceso anticipado y prioridad logística para blindar su experiencia."),
            ("Loyal", BLUE, "Cross-sell y combos personalizados para elevar ticket y frecuencia trimestral."),
            ("Promising", PURPLE, "Cupón de 2da compra en los primeros 30 días para convertir en hábito."),
            ("At Risk / Lost", RED, "Campaña win-back segmentada + encuesta de fricción en entrega."),
        ]
        for col, (seg, color, action) in zip(crm_cols, crm_meta):
            sub_p = prof[prof["segment_name"] == seg]
            if len(sub_p):
                row = sub_p.iloc[0]
                stats_txt = f"<b>{int(row['clientes']):,}</b> clientes · Ticket <b>R$ {row['monetary']:.0f}</b> · {row['pct_ingresos']:.1f}% ingresos"
            else:
                stats_txt = "Sin datos con el filtro actual"
            col.markdown(
                f"""
                <div class="hud-box-inner" style="border-color:{color}88;">
                    <div style="font-size:0.86rem;font-weight:800;color:{color};">{seg.upper()}</div>
                    <div style="font-size:0.78rem;color:{TXT_LIGHT};margin:6px 0;">{stats_txt}</div>
                    <div style="font-size:0.76rem;color:{TXT_MUTED};">{action}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.info("Ejecuta `notebooks/02_rfm_segmentation.ipynb` para generar `rfm_segments.csv`.")

# ======================== TAB 5: REVIEWS Y SENTIMIENTO ========================
with tab5:
    rv_l, rv_r = st.columns([1.15, 1])
    with rv_l:
        revs = query_duckdb(f"""
            SELECT r.review_score, COUNT(*) AS reviews
            FROM fact_reviews r
            JOIN fact_orders f ON r.order_id = f.order_id
            JOIN dim_customer c ON f.customer_key = c.customer_key
            JOIN dim_date d ON f.date_key = d.date_key
            {rfm_join}
            WHERE {WHERE_SQL}
            GROUP BY 1 ORDER BY 1
        """)
        color_map = {1: RED, 2: AMBER, 3: PURPLE, 4: CYAN_ALT, 5: CYAN}
        fig_rv = go.Figure(go.Bar(
            x=[f"{int(s)} ★" for s in revs["review_score"]],
            y=revs["reviews"],
            marker_color=[color_map.get(int(s), CYAN) for s in revs["review_score"]],
            text=revs["reviews"], textposition="auto",
        ))
        apply_hud_fig(fig_rv, height=370, title="Distribución de calificaciones (1 a 5 estrellas)")
        st.plotly_chart(fig_rv, use_container_width=True)

    with rv_r:
        imp = query_duckdb(f"""
            SELECT CASE WHEN f.is_late THEN 'Con retraso' ELSE 'A tiempo' END AS estado,
                   ROUND(100.0 * SUM(CASE WHEN r.review_score <= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS neg_pct,
                   ROUND(AVG(r.review_score), 2) AS avg_star
            FROM fact_reviews r
            JOIN fact_orders f ON r.order_id = f.order_id
            JOIN dim_customer c ON f.customer_key = c.customer_key
            JOIN dim_date d ON f.date_key = d.date_key
            {rfm_join}
            WHERE {WHERE_SQL}
            GROUP BY 1
        """)
        fig_imp = go.Figure(go.Bar(
            x=imp["estado"], y=imp["neg_pct"],
            marker_color=[RED if e == "Con retraso" else CYAN for e in imp["estado"]],
            text=[f"{v:.1f}%" for v in imp["neg_pct"]], textposition="outside",
        ))
        apply_hud_fig(fig_imp, height=370, title="% Reseñas negativas (1–2★): A tiempo vs Con retraso")
        fig_imp.update_layout(yaxis=dict(title="% Negativas", range=[0, max(65, float(imp["neg_pct"].max()) * 1.25)], gridcolor=GRID_HUD))
        st.plotly_chart(fig_imp, use_container_width=True)

    if len(imp) == 2:
        ot_v = float(imp[imp["estado"] == "A tiempo"]["neg_pct"].iloc[0])
        lt_v = float(imp[imp["estado"] == "Con retraso"]["neg_pct"].iloc[0])
        mult = lt_v / max(ot_v, 0.1)
        st.markdown(
            f"""
            <div class="hud-box" style="border-color:rgba(239,68,68,0.5);">
                <b style="color:#F87171;">⚠️ Hallazgo clave de negocio:</b>
                Un pedido entregado con retraso genera <b style="color:{TXT_LIGHT};">{lt_v:.1f}%</b> de reseñas negativas (1–2★),
                frente a solo <b style="color:{CYAN};">{ot_v:.1f}%</b> cuando llega a tiempo — un incremento de
                <b style="color:#F87171;">×{mult:.1f}</b>. Por eso predecir el retraso <i>antes</i> del despacho tiene impacto directo en NPS y recompra.
            </div>
            """,
            unsafe_allow_html=True,
        )

# ======================== TAB 6: PREDICTOR ML & VALOR ========================
with tab6:
    if artifact is None:
        st.warning("No se encontró `models/delay_model.pkl` enriquecido. Ejecuta `python src/train.py`.")
    else:
        bm = artifact["metrics"]
        bs = artifact.get("business_stats", {})
        thr = float(artifact["threshold"])
        hi_thr = float(artifact.get("high_risk_threshold", max(thr * 1.5, 0.18)))
        base_rate = float(artifact.get("base_rate", 0.081))

        # 1. Explicador ejecutivo: Cómo funciona y qué valor aporta
        st.markdown("### 🧠 ¿Cómo funciona el motor predictivo y qué valor aporta?")
        p1, p2, p3, p4 = st.columns(4)
        steps_info = [
            ("1", "Momento exacto", "Se ejecuta justo al aprobarse el pago, <b>antes de despachar</b> el paquete (cero datos futuros)."),
            ("2", "Señales logísticas", f"Cruza <b>{len(artifact['features'])} variables</b>: distancia Haversine real, velocidad SLA requerida, peso, volumen, ruta y estacionalidad."),
            ("3", "Scoring calibrado", f"<b>{artifact['model_name']}</b> estima la probabilidad real de retraso (ROC-AUC <b>{bm['roc_auc']:.4f}</b>, Brier <b>{bm['brier_score']:.4f}</b>)."),
            ("4", "Acción explicable", f"SHAP explica en español <i>por qué</i> cada pedido tiene riesgo. El Top 20% captura <b>{bm['top20_capture_pct']:.1f}%</b> de retrasos (<b>{bm['top20_lift']:.2f}×</b>)."),
        ]
        for col, (num, title, desc) in zip([p1, p2, p3, p4], steps_info):
            col.markdown(
                f"""
                <div class="hud-box-inner">
                    <div style="margin-bottom:6px;"><span class="hud-step-num">{num}</span><b style="font-size:0.9rem;color:{TXT_LIGHT};">{title}</b></div>
                    <div style="font-size:0.79rem;color:{TXT_MUTED};line-height:1.45;">{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

        # Calculadora interactiva de ROI / impacto operativo (Top 10% crítico)
        with st.expander("💰 Calculadora interactiva de Valor de Negocio (ROI mensual)", expanded=False):
            rc1, rc2, rc3, rc4 = st.columns(4)
            roi_orders = rc1.slider("Pedidos mensuales", 1000, 30000, int(bs.get("monthly_delivered_orders_2018", 6500)), 500)
            roi_save = rc2.slider("% retrasos mitigables", 10, 70, 35, 5)
            roi_loss = rc3.slider("Costo reseña 1–2★ / LTV (R$)", 40, 300, 120, 10)
            roi_cost = rc4.slider("Costo alerta automática (R$)", 0.5, 25.0, 2.5, 0.5)

            flagged_orders = int(round(roi_orders * 0.10))
            expected_late_in_top10 = roi_orders * base_rate * (bm["top10_capture_pct"] / 100.0)
            avoided_late = expected_late_in_top10 * (roi_save / 100.0)
            extra_neg_diff = (bs.get("late_neg_review_pct", 54.0) - bs.get("ontime_neg_review_pct", 9.2)) / 100.0
            avoided_neg_reviews = avoided_late * extra_neg_diff
            gross_benefit = avoided_neg_reviews * roi_loss
            interv_cost = flagged_orders * roi_cost
            net_value = gross_benefit - interv_cost
            roi_pct = (net_value / max(interv_cost, 1)) * 100.0

            rm1, rm2, rm3, rm4 = st.columns(4)
            rm1.markdown(render_kpi_card("Priorizados", f"{flagged_orders:,}", f"{bm['top10_capture_pct']:.0f}% retrasos capturados", "Top 10%"), unsafe_allow_html=True)
            rm2.markdown(render_kpi_card("Evitadas", f"{avoided_neg_reviews:.0f} / mes", f"{avoided_late:.0f} retrasos mitigados", "NPS"), unsafe_allow_html=True)
            rm3.markdown(render_kpi_card("Ahorro Neto", f"R$ {net_value:,.0f}", f"Costo: R$ {interv_cost:,.0f} / mes", "Neto", warn=net_value < 0), unsafe_allow_html=True)
            rm4.markdown(render_kpi_card("ROI Estimado", f"{roi_pct:.0f}%", "Sobre costo de alerta", "ROI", warn=roi_pct < 0), unsafe_allow_html=True)

        st.markdown("---")

        # 2. Simulador interactivo con 3 escenarios preconfigurados
        st.markdown("### 🎮 Simulador de Pedido en Tiempo Real + Explicación SHAP")

        top_cats = sorted(artifact.get("top_categories", ["bed_bath_table", "health_beauty", "sports_leisure", "other"]))
        if "other" not in top_cats:
            top_cats.append("other")
        sorted_states = sorted(BRAZIL_STATE_FALLBACK.keys())

        PRESETS = {
            "local": {
                "customer_state": "SP", "seller_state": "SP",
                "product_category": top_cats[0],
                "total_price": 115.0, "total_freight": 14.0,
                "total_weight_g": 650, "total_volume_cm3": 4500,
                "estimated_days": 14, "approval_hours": 1.0,
                "items_in_order": 1, "purchase_month": 6, "purchase_dow": 1, "purchase_hour": 14,
            },
            "critical": {
                "customer_state": "AL", "seller_state": "SP",
                "product_category": "furniture_decor" if "furniture_decor" in top_cats else top_cats[0],
                "total_price": 180.0, "total_freight": 48.0,
                "total_weight_g": 4200, "total_volume_cm3": 28000,
                "estimated_days": 12, "approval_hours": 36.0,
                "items_in_order": 2, "purchase_month": 3, "purchase_dow": 4, "purchase_hour": 21,
            },
            "bf_heavy": {
                "customer_state": "RJ", "seller_state": "SC",
                "product_category": "bed_bath_table" if "bed_bath_table" in top_cats else top_cats[0],
                "total_price": 320.0, "total_freight": 56.0,
                "total_weight_g": 8500, "total_volume_cm3": 45000,
                "estimated_days": 18, "approval_hours": 14.0,
                "items_in_order": 2, "purchase_month": 11, "purchase_dow": 4, "purchase_hour": 18,
            },
        }

        if "sim_state" not in st.session_state:
            st.session_state.sim_state = dict(PRESETS["critical"])
        if "sim_version" not in st.session_state:
            st.session_state.sim_version = 0

        pb1, pb2, pb3, pb4 = st.columns([1.15, 1.15, 1.15, 1.25])
        if pb1.button("⚡ Local rápido (SP→SP)", use_container_width=True):
            st.session_state.sim_state = dict(PRESETS["local"])
            st.session_state.sim_version += 1
            st.rerun()
        if pb2.button("⚠️ Ruta crítica (SP→AL)", use_container_width=True):
            st.session_state.sim_state = dict(PRESETS["critical"])
            st.session_state.sim_version += 1
            st.rerun()
        if pb3.button("📦 Black Friday (SC→RJ)", use_container_width=True):
            st.session_state.sim_state = dict(PRESETS["bf_heavy"])
            st.session_state.sim_version += 1
            st.rerun()
        pb4.caption("Haz clic en un escenario o ajusta cualquier campo: riesgo y SHAP se recalculan al instante.")

        s = st.session_state.sim_state
        sv = st.session_state.sim_version
        fc1, fc2, fc3 = st.columns(3)

        with fc1:
            st.markdown("**📍 Ruta y promesa SLA**")
            in_sstate = st.selectbox("Estado vendedor (origen)", sorted_states, index=sorted_states.index(s["seller_state"]), key=f"s_st_{sv}")
            in_cstate = st.selectbox("Estado cliente (destino)", sorted_states, index=sorted_states.index(s["customer_state"]), key=f"c_st_{sv}")
            in_est = st.slider("Días prometidos al cliente (SLA)", 3, 60, int(s["estimated_days"]), key=f"est_{sv}")
            in_app = st.slider("Horas hasta aprobación pago", 0.0, 96.0, float(s["approval_hours"]), 1.0, key=f"app_{sv}")

        with fc2:
            st.markdown("**📦 Producto y paquete**")
            in_cat = st.selectbox("Categoría principal", top_cats, index=top_cats.index(s["product_category"]) if s["product_category"] in top_cats else 0, key=f"cat_{sv}")
            in_price = st.number_input("Precio total productos (R$)", 10.0, 10000.0, float(s["total_price"]), 10.0, key=f"prc_{sv}")
            in_freight = st.number_input("Flete total (R$)", 1.0, 500.0, float(s["total_freight"]), 2.0, key=f"frt_{sv}")
            in_weight = st.number_input("Peso total paquete (g)", 50, 40000, int(s["total_weight_g"]), 250, key=f"wgt_{sv}")

        with fc3:
            st.markdown("**🗓️ Volumen y estacionalidad**")
            in_vol = st.number_input("Volumen paquete (cm³)", 200, 200000, int(s["total_volume_cm3"]), 1000, key=f"vol_{sv}")
            in_items = st.number_input("Ítems en el pedido", 1, 15, int(s["items_in_order"]), 1, key=f"itm_{sv}")
            dow_names = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
            in_month = st.slider("Mes de compra", 1, 12, int(s["purchase_month"]), key=f"mon_{sv}")
            in_dow_lbl = st.selectbox("Día de compra", dow_names, index=int(s["purchase_dow"]), key=f"dow_{sv}")
            in_hour = 14

        sim_inputs = {
            "seller_state": in_sstate,
            "customer_state": in_cstate,
            "product_category": in_cat,
            "total_price": in_price,
            "total_freight": in_freight,
            "total_weight_g": in_weight,
            "total_volume_cm3": in_vol,
            "estimated_days": in_est,
            "approval_hours": in_app,
            "items_in_order": in_items,
            "purchase_month": in_month,
            "purchase_dow": dow_names.index(in_dow_lbl),
            "purchase_hour": in_hour,
        }

        prob, dist_km, route_rate, drivers_df, _ = compute_single_prediction(artifact, sim_inputs)
        rel_risk = prob / max(base_rate, 1e-6)
        neg_rev_est = (
            prob * bs.get("late_neg_review_pct", 54.0)
            + (1 - prob) * bs.get("ontime_neg_review_pct", 9.2)
        )

        if prob >= hi_thr:
            tier_label, tier_color, tier_bg = "RIESGO CRÍTICO", RED, "rgba(239,68,68,0.14)"
        elif prob >= thr:
            tier_label, tier_color, tier_bg = "RIESGO MODERADO / ALTO", AMBER, "rgba(245,158,11,0.14)"
        else:
            tier_label, tier_color, tier_bg = "RIESGO BAJO", CYAN, "rgba(20,241,217,0.12)"

        st.markdown(
            f"<div style='font-size:0.82rem;color:{TXT_MUTED};margin:4px 0 14px 0;'>"
            f"📏 Distancia Haversine calculada: <b style='color:{CYAN};'>{dist_km:,.0f} km</b> &nbsp;·&nbsp; "
            f"Velocidad requerida: <b style='color:{TXT_LIGHT};'>{dist_km / max(in_est,1):.0f} km/día</b> &nbsp;·&nbsp; "
            f"Tasa histórica ruta ({in_sstate}→{in_cstate}): <b style='color:{TXT_LIGHT};'>{route_rate*100:.1f}%</b>"
            f"</div>",
            unsafe_allow_html=True,
        )

        res_l, res_r = st.columns([1, 1.45])
        with res_l:
            fig_g = go.Figure(go.Indicator(
                mode="gauge+number",
                value=prob * 100,
                number={"suffix": "%", "font": {"size": 42, "color": tier_color}},
                title={"text": f"<b>{tier_label}</b><br><span style='font-size:12px;color:{TXT_MUTED}'>Media histórica Olist: {base_rate*100:.1f}%</span>", "font": {"color": tier_color, "size": 15}},
                gauge={
                    "axis": {"range": [0, max(50, round(prob * 130, -1))], "tickcolor": TXT_MUTED},
                    "bar": {"color": tier_color},
                    "bgcolor": BG_INNER,
                    "borderwidth": 1,
                    "bordercolor": GRID_HUD,
                    "steps": [
                        {"range": [0, thr * 100], "color": "rgba(20,241,217,0.16)"},
                        {"range": [thr * 100, hi_thr * 100], "color": "rgba(245,158,11,0.18)"},
                        {"range": [hi_thr * 100, 100], "color": "rgba(239,68,68,0.20)"},
                    ],
                    "threshold": {"line": {"color": TXT_LIGHT, "width": 3}, "value": thr * 100},
                },
            ))
            apply_hud_fig(fig_g, height=300)
            fig_g.update_layout(margin=dict(l=26, r=26, t=52, b=16))
            st.plotly_chart(fig_g, use_container_width=True)

            st.markdown(
                f"""
                <div class="hud-box-inner" style="border-color:{tier_color}88;background:{tier_bg};">
                    <div style="font-size:0.8rem;color:{TXT_LIGHT};">
                        • Riesgo relativo: <b style="color:{tier_color};">{rel_risk:.2f}×</b> vs promedio nacional<br>
                        • Prob. esperada de mala reseña (1–2★): <b>{neg_rev_est:.1f}%</b><br>
                        • Umbral F1 óptimo: <b>{thr*100:.1f}%</b> · Crítico (Top 10%): <b>{hi_thr*100:.1f}%</b>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with res_r:
            d_plot = drivers_df.sort_values("shap")
            max_abs = max(float(d_plot["abs_shap"].max()), 0.3)
            fig_shap = go.Figure(go.Bar(
                x=d_plot["shap"],
                y=d_plot["label"],
                orientation="h",
                marker_color=[RED if v > 0 else CYAN for v in d_plot["shap"]],
                text=[f"{v:+.2f}" for v in d_plot["shap"]],
                textposition="outside",
                cliponaxis=False,
            ))
            apply_hud_fig(fig_shap, height=390, title="¿Por qué este pedido tiene este riesgo? (SHAP local)")
            fig_shap.update_layout(
                xaxis=dict(
                    range=[-max_abs * 1.42, max_abs * 1.42],
                    title="Impacto SHAP (→ sube riesgo · ← reduce riesgo)",
                    gridcolor=GRID_HUD,
                    zerolinecolor=TXT_LIGHT,
                ),
                yaxis=dict(title=""),
                margin=dict(l=16, r=36, t=54, b=46),
            )
            st.plotly_chart(fig_shap, use_container_width=True)

        # Plan de acción operativo dinámico
        top_pos = drivers_df[drivers_df["shap"] > 0].head(2)["label"].tolist()
        reasons_txt = " y ".join(f"<b>{r}</b>" for r in top_pos) if top_pos else "perfil balanceado de la orden"
        if prob >= hi_thr:
            action_items = [
                f"<b>Reasignar transportadora express</b> o salida prioritaria el mismo día (factores críticos: {reasons_txt}).",
                f"<b>Recalibrar promesa SLA</b> en checkout (+4 a +7 días de margen en la ruta {in_sstate}→{in_cstate}).",
                "<b>Activar monitoreo proactivo</b> por WhatsApp/email si el despacho supera las 48 h.",
            ]
        elif prob >= thr:
            action_items = [
                f"<b>Priorizar picking/empaque</b> dentro de las próximas 24 h (vigilar: {reasons_txt}).",
                "<b>Enviar tracking anticipado</b> para gestionar expectativas del cliente.",
                "<b>Validar disponibilidad</b> del vendedor para evitar retraso de entrega al courier.",
            ]
        else:
            action_items = [
                "<b>Flujo estándar aprobado:</b> no requiere sobrecosto logístico ni intervención manual.",
                "<b>Mantener SLA actual</b> para proteger margen y conversión en checkout.",
            ]
        items_html = "".join(f"<li style='margin:4px 0;'>{it}</li>" for it in action_items)
        st.markdown(
            f"""
            <div class="hud-box" style="border-color:{tier_color}77;margin-top:8px;">
                <div style="font-size:0.9rem;font-weight:800;color:{tier_color};margin-bottom:6px;">✅ PLAN DE ACCIÓN OPERATIVA RECOMENDADO ({tier_label})</div>
                <ul style="margin:0;padding-left:20px;font-size:0.84rem;color:{TXT_LIGHT};">{items_html}</ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 3. Transparencia y evaluación del modelo
        st.markdown("---")
        st.markdown("### 📈 Transparencia del Modelo, Benchmark y Curva de Lift")
        comp_df = pd.DataFrame(artifact.get("model_comparison", []))
        if len(comp_df):
            show_cols = ["model", "roc_auc", "pr_auc", "f1", "precision", "recall", "brier_score", "top20_capture_pct", "top20_lift"]
            st.dataframe(
                comp_df[show_cols].rename(columns={
                    "model": "Modelo", "roc_auc": "ROC-AUC", "pr_auc": "PR-AUC",
                    "f1": "F1", "precision": "Prec.", "recall": "Recall",
                    "brier_score": "Brier", "top20_capture_pct": "Captura 20%",
                    "top20_lift": "Lift 20%",
                }),
                use_container_width=True,
                hide_index=True,
            )

        ev1, ev2 = st.columns([1.2, 1])
        with ev1:
            dec_df = pd.DataFrame(artifact.get("decile_lift", []))
            if len(dec_df):
                fig_dec = go.Figure()
                fig_dec.add_trace(go.Bar(
                    x=[f"D{d}" for d in dec_df["decile"]], y=dec_df["late_rate_pct"],
                    name="Tasa retraso (%)", marker_color=BLUE,
                ))
                fig_dec.add_trace(go.Scatter(
                    x=[f"D{d}" for d in dec_df["decile"]], y=dec_df["cum_capture_pct"],
                    name="% Acum. capturado", yaxis="y2",
                    mode="lines+markers", line=dict(color=CYAN, width=2.5),
                ))
                apply_hud_fig(fig_dec, height=350, title="Captura de retrasos por decil (D1 = mayor riesgo)")
                fig_dec.update_layout(
                    margin=dict(l=44, r=44, t=72, b=42),
                    yaxis=dict(title="% retraso en decil", gridcolor=GRID_HUD),
                    yaxis2=dict(title="% acumulado", overlaying="y", side="right", range=[0, 105], showgrid=False, color=CYAN),
                    legend=dict(orientation="h", yanchor="bottom", y=1.06, xanchor="right", x=1),
                )
                st.plotly_chart(fig_dec, use_container_width=True)

        with ev2:
            g_shap = pd.DataFrame(artifact.get("global_shap", [])).head(10).sort_values("mean_abs_shap")
            if len(g_shap):
                fig_gs = go.Figure(go.Bar(
                    x=g_shap["mean_abs_shap"], y=g_shap["label"], orientation="h",
                    marker_color=[RED if c > 0 else CYAN for c in g_shap["corr_direction"]],
                ))
                apply_hud_fig(fig_gs, height=350, title="Top 10 factores globales (|SHAP|)")
                fig_gs.update_layout(xaxis_title="Impacto medio |SHAP|")
                st.plotly_chart(fig_gs, use_container_width=True)

        # Matriz de confusión compacta
        cm = np.array(bm.get("confusion_matrix", [[0, 0], [0, 0]]))
        if cm.shape == (2, 2):
            fig_cm = go.Figure(go.Heatmap(
                z=cm,
                x=["Predicho: A tiempo", "Predicho: Retraso"],
                y=["Real: A tiempo", "Real: Retraso"],
                text=[[f"{cm[r,c]:,}" for c in range(2)] for r in range(2)],
                texttemplate="%{text}",
                textfont=dict(size=16, color=TXT_LIGHT),
                colorscale=[[0, "#181A2E"], [0.5, "#1E4E79"], [1, "#0E7490"]],
                showscale=False,
            ))
            apply_hud_fig(fig_cm, height=250, title=f"Matriz de confusión en test ({artifact['n_test']:,} pedidos · umbral {thr*100:.1f}%)")
            st.plotly_chart(fig_cm, use_container_width=True)
