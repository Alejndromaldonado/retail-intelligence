"""Feature engineering para los modelos de ML."""
import duckdb
import numpy as np
import pandas as pd


STATE_TO_REGION = {
    "AC": "Norte", "AM": "Norte", "AP": "Norte", "PA": "Norte",
    "RO": "Norte", "RR": "Norte", "TO": "Norte",
    "AL": "Nordeste", "BA": "Nordeste", "CE": "Nordeste", "MA": "Nordeste",
    "PB": "Nordeste", "PE": "Nordeste", "PI": "Nordeste", "RN": "Nordeste", "SE": "Nordeste",
    "DF": "Centro-Oeste", "GO": "Centro-Oeste", "MS": "Centro-Oeste", "MT": "Centro-Oeste",
    "ES": "Sudeste", "MG": "Sudeste", "RJ": "Sudeste", "SP": "Sudeste",
    "PR": "Sul", "RS": "Sul", "SC": "Sul",
}

BRAZIL_STATE_FALLBACK = {
    "AC": (-9.97, -67.81), "AL": (-9.65, -35.73), "AM": (-3.10, -60.02), "AP": (0.03, -51.07),
    "BA": (-12.97, -38.51), "CE": (-3.72, -38.54), "DF": (-15.79, -47.88), "ES": (-20.32, -40.34),
    "GO": (-16.68, -49.25), "MA": (-2.53, -44.30), "MG": (-19.92, -43.94), "MS": (-20.47, -54.62),
    "MT": (-15.60, -56.10), "PA": (-1.46, -48.50), "PB": (-7.12, -34.86), "PE": (-8.05, -34.88),
    "PI": (-5.09, -42.80), "PR": (-25.43, -49.27), "RJ": (-22.91, -43.17), "RN": (-5.79, -35.21),
    "RO": (-8.76, -63.90), "RR": (2.82, -60.67), "RS": (-30.03, -51.23), "SC": (-27.59, -48.55),
    "SE": (-10.91, -37.07), "SP": (-23.55, -46.63), "TO": (-10.18, -48.33),
}

NUMERIC_FEATURES = [
    "distance_km",
    "same_state",
    "same_region",
    "estimated_days",
    "shipping_limit_days",
    "approval_hours",
    "km_per_est_day",
    "freight_per_km",
    "items_in_order",
    "total_price",
    "total_freight",
    "freight_ratio",
    "total_weight_g",
    "total_volume_cm3",
    "freight_per_kg",
    "purchase_month",
    "month_sin",
    "month_cos",
    "purchase_dow",
    "purchase_hour",
    "is_weekend",
    "route_late_rate",
]

CATEGORICAL_FEATURES = [
    "customer_region",
    "seller_region",
    "product_category",
]

FEATURE_LABELS_ES = {
    "distance_km": "Distancia ruta (km)",
    "same_state": "Mismo estado (cliente/vendedor)",
    "same_region": "Misma región geográfica",
    "estimated_days": "Plazo prometido SLA (días)",
    "shipping_limit_days": "Límite despacho vendedor (días)",
    "approval_hours": "Tiempo aprobación pago (horas)",
    "km_per_est_day": "Velocidad requerida (km/día)",
    "freight_per_km": "Costo flete por km (R$/km)",
    "items_in_order": "Ítems en el pedido",
    "total_price": "Valor productos (R$)",
    "total_freight": "Valor flete (R$)",
    "freight_ratio": "Ratio flete / precio",
    "total_weight_g": "Peso total paquete (g)",
    "total_volume_cm3": "Volumen total paquete (cm³)",
    "freight_per_kg": "Costo flete por kg (R$/kg)",
    "purchase_month": "Mes de compra",
    "month_sin": "Estacionalidad mensual (sin)",
    "month_cos": "Estacionalidad mensual (cos)",
    "purchase_dow": "Día de la semana",
    "purchase_hour": "Hora de compra",
    "is_weekend": "Compra en fin de semana",
    "route_late_rate": "Tasa histórica de retraso ruta",
    "customer_region": "Región destino",
    "seller_region": "Región origen",
    "product_category": "Categoría producto",
}


def haversine_km(lat1, lng1, lat2, lng2):
    """Calcula distancia Haversine vectorizada en km entre coordenadas lat/lng."""
    r = 6371.0
    lat1_r = np.radians(np.asarray(lat1, dtype=float))
    lng1_r = np.radians(np.asarray(lng1, dtype=float))
    lat2_r = np.radians(np.asarray(lat2, dtype=float))
    lng2_r = np.radians(np.asarray(lng2, dtype=float))
    dlat = lat2_r - lat1_r
    dlng = lng2_r - lng1_r
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1_r) * np.cos(lat2_r) * np.sin(dlng / 2.0) ** 2
    c = 2.0 * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))
    return r * c


def format_feature_label_es(col_name: str) -> str:
    """Convierte nombres de features (incluyendo one-hot) a etiquetas legibles en español."""
    if col_name in FEATURE_LABELS_ES:
        return FEATURE_LABELS_ES[col_name]
    for prefix, label in [
        ("customer_region_", "Destino: "),
        ("seller_region_", "Origen: "),
        ("product_category_", "Categoría: "),
    ]:
        if col_name.startswith(prefix):
            val = col_name[len(prefix):].replace("_", " ").title()
            return f"{label}{val}"
    return col_name.replace("_", " ").title()


def load_delay_dataset(db_path: str):
    """Carga todas las tablas necesarias desde DuckDB para el modelo de retrasos."""
    con = duckdb.connect(str(db_path), read_only=True)
    orders = con.execute("SELECT * FROM orders").fetchdf()
    items = con.execute("SELECT * FROM order_items").fetchdf()
    customers = con.execute("SELECT * FROM customers").fetchdf()
    sellers = con.execute("SELECT * FROM sellers").fetchdf()
    products = con.execute("SELECT * FROM products").fetchdf()
    geo = con.execute(
        "SELECT zip_code_prefix, AVG(lat) AS lat, AVG(lng) AS lng, MAX(state) AS state "
        "FROM dim_geography GROUP BY 1"
    ).fetchdf()
    cat_trans = con.execute("SELECT * FROM category_translation").fetchdf()
    con.close()
    return orders, items, customers, sellers, products, geo, cat_trans


def _build_geo_lookups(geo_df, customers_df, sellers_df):
    """Genera diccionarios de lat/lng por zip_code_prefix y por estado (fallback)."""
    if geo_df is not None and len(geo_df) > 0:
        g = geo_df.copy()
        if "zip_code_prefix" in g.columns:
            zip_col, lat_col, lng_col = "zip_code_prefix", "lat", "lng"
            st_col = "state" if "state" in g.columns else None
        else:
            zip_col = "geolocation_zip_code_prefix"
            lat_col = "geolocation_lat"
            lng_col = "geolocation_lng"
            st_col = "geolocation_state" if "geolocation_state" in g.columns else None
        g[zip_col] = pd.to_numeric(g[zip_col], errors="coerce")
        g = g.dropna(subset=[zip_col, lat_col, lng_col])
        g[zip_col] = g[zip_col].astype(int)
        # Filtrar coordenadas fuera de Brasil para evitar outliers erróneos
        g = g[(g[lat_col].between(-35.0, 6.0)) & (g[lng_col].between(-75.0, -32.0))]
        zip_coords = g.groupby(zip_col)[[lat_col, lng_col]].mean().rename(
            columns={lat_col: "lat", lng_col: "lng"}
        )
        if st_col:
            state_coords_df = g.groupby(st_col)[[lat_col, lng_col]].median().rename(
                columns={lat_col: "lat", lng_col: "lng"}
            )
            state_coords = {
                st: (float(row["lat"]), float(row["lng"]))
                for st, row in state_coords_df.iterrows()
            }
        else:
            state_coords = dict(BRAZIL_STATE_FALLBACK)
    else:
        zip_coords = pd.DataFrame(columns=["lat", "lng"])
        state_coords = dict(BRAZIL_STATE_FALLBACK)

    # Garantizar cobertura de los 27 estados
    for st, coords in BRAZIL_STATE_FALLBACK.items():
        state_coords.setdefault(st, coords)
    return zip_coords, state_coords


def build_delay_features(
    orders_df,
    items_df,
    customers_df,
    sellers_df,
    products_df,
    geo=None,
    cat_trans=None,
    top_n_categories: int = 20,
):
    """Construye el dataset leak-free a nivel de pedido único (1 fila = 1 order_id entregado)."""
    # 1. Filtrar solo pedidos entregados con fechas válidas
    ord_df = orders_df[orders_df["order_status"] == "delivered"].copy()
    for col in [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]:
        ord_df[col] = pd.to_datetime(ord_df[col], errors="coerce")

    ord_df = ord_df.dropna(
        subset=["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"]
    )
    ord_df["is_late"] = (
        ord_df["order_delivered_customer_date"] > ord_df["order_estimated_delivery_date"]
    ).astype(int)

    # 2. Enriquecer ítems con producto y vendedor y traducir categoría
    it = items_df.copy()
    it["shipping_limit_date"] = pd.to_datetime(it["shipping_limit_date"], errors="coerce")
    prod = products_df.copy()
    if cat_trans is not None and len(cat_trans) > 0:
        prod = prod.merge(
            cat_trans[["product_category_name", "product_category_name_english"]],
            on="product_category_name",
            how="left",
        )
        prod["cat_clean"] = (
            prod["product_category_name_english"]
            .fillna(prod["product_category_name"])
            .fillna("other")
        )
    else:
        prod["cat_clean"] = prod["product_category_name"].fillna("other")

    prod["product_weight_g"] = pd.to_numeric(prod["product_weight_g"], errors="coerce")
    prod["item_volume_cm3"] = (
        pd.to_numeric(prod["product_length_cm"], errors="coerce")
        * pd.to_numeric(prod["product_height_cm"], errors="coerce")
        * pd.to_numeric(prod["product_width_cm"], errors="coerce")
    )

    it = it.merge(
        prod[["product_id", "cat_clean", "product_weight_g", "item_volume_cm3"]],
        on="product_id",
        how="left",
    )
    it = it.merge(
        sellers_df[["seller_id", "seller_state", "seller_zip_code_prefix"]],
        on="seller_id",
        how="left",
    )

    # Agregación comercial y física a nivel order_id (sin fuga de ítems duplicados)
    agg_items = (
        it.groupby("order_id", as_index=False)
        .agg(
            items_in_order=("order_item_id", "count"),
            total_price=("price", "sum"),
            total_freight=("freight_value", "sum"),
            total_weight_g=("product_weight_g", "sum"),
            total_volume_cm3=("item_volume_cm3", "sum"),
            min_shipping_limit_date=("shipping_limit_date", "min"),
        )
    )

    # Ítem principal (mayor precio) define vendedor y categoría dominante
    primary_item = (
        it.sort_values(["order_id", "price"], ascending=[True, False])
        .drop_duplicates(subset=["order_id"], keep="first")[
            ["order_id", "seller_id", "seller_state", "seller_zip_code_prefix", "cat_clean"]
        ]
        .rename(columns={"cat_clean": "product_category_raw"})
    )

    # 3. Unir todo en 1 fila por pedido
    df = ord_df.merge(agg_items, on="order_id", how="inner")
    df = df.merge(primary_item, on="order_id", how="left")
    df = df.merge(
        customers_df[["customer_id", "customer_state", "customer_zip_code_prefix"]],
        on="customer_id",
        how="left",
    )

    # 4. Categorías top-N + "other"
    top_cats = (
        df["product_category_raw"].value_counts().head(top_n_categories).index.tolist()
    )
    df["product_category"] = np.where(
        df["product_category_raw"].isin(top_cats),
        df["product_category_raw"],
        "other",
    )

    # 5. Geografía y distancia Haversine
    zip_coords, state_coords = _build_geo_lookups(geo, customers_df, sellers_df)
    c_zip = pd.to_numeric(df["customer_zip_code_prefix"], errors="coerce")
    s_zip = pd.to_numeric(df["seller_zip_code_prefix"], errors="coerce")

    df["cust_lat"] = c_zip.map(zip_coords["lat"]) if len(zip_coords) else np.nan
    df["cust_lng"] = c_zip.map(zip_coords["lng"]) if len(zip_coords) else np.nan
    df["sell_lat"] = s_zip.map(zip_coords["lat"]) if len(zip_coords) else np.nan
    df["sell_lng"] = s_zip.map(zip_coords["lng"]) if len(zip_coords) else np.nan

    # Fallback a centroide del estado
    df["cust_lat"] = df["cust_lat"].fillna(df["customer_state"].map(lambda s: state_coords.get(s, (-14.24, -51.93))[0]))
    df["cust_lng"] = df["cust_lng"].fillna(df["customer_state"].map(lambda s: state_coords.get(s, (-14.24, -51.93))[1]))
    df["sell_lat"] = df["sell_lat"].fillna(df["seller_state"].map(lambda s: state_coords.get(s, (-23.55, -46.63))[0]))
    df["sell_lng"] = df["sell_lng"].fillna(df["seller_state"].map(lambda s: state_coords.get(s, (-23.55, -46.63))[1]))

    df["distance_km"] = np.clip(
        haversine_km(df["cust_lat"], df["cust_lng"], df["sell_lat"], df["sell_lng"]),
        0.0,
        5000.0,
    )
    df["same_state"] = (df["customer_state"] == df["seller_state"]).astype(int)
    df["customer_region"] = df["customer_state"].map(STATE_TO_REGION).fillna("Sudeste")
    df["seller_region"] = df["seller_state"].map(STATE_TO_REGION).fillna("Sudeste")
    df["same_region"] = (df["customer_region"] == df["seller_region"]).astype(int)

    # 6. Tiempos pre-envío y velocidad SLA requerida (cero fuga post-despacho)
    df["estimated_days"] = np.clip(
        (df["order_estimated_delivery_date"] - df["order_purchase_timestamp"]).dt.total_seconds() / 86400.0,
        1.0,
        90.0,
    )
    raw_ship_lim = (
        df["min_shipping_limit_date"] - df["order_purchase_timestamp"]
    ).dt.total_seconds() / 86400.0
    df["shipping_limit_days"] = np.clip(raw_ship_lim.fillna(6.0), 1.0, 45.0)

    raw_app = (df["order_approved_at"] - df["order_purchase_timestamp"]).dt.total_seconds() / 3600.0
    app_median = float(np.nanmedian(raw_app.clip(0.0, 168.0))) if raw_app.notna().any() else 0.5
    df["approval_hours"] = np.clip(raw_app.fillna(app_median), 0.0, 168.0)

    df["km_per_est_day"] = df["distance_km"] / np.maximum(df["estimated_days"], 1.0)
    df["freight_per_km"] = df["total_freight"] / np.maximum(df["distance_km"], 10.0)

    # 7. Variables físicas y comerciales
    w_valid = df["total_weight_g"].replace(0, np.nan)
    w_med = float(w_valid.median()) if w_valid.notna().any() else 700.0
    df["total_weight_g"] = np.clip(w_valid.fillna(w_med), 50.0, 60000.0)

    v_valid = df["total_volume_cm3"].replace(0, np.nan)
    v_med = float(v_valid.median()) if v_valid.notna().any() else 6000.0
    df["total_volume_cm3"] = np.clip(v_valid.fillna(v_med), 100.0, 300000.0)

    df["freight_ratio"] = np.clip(
        df["total_freight"] / np.maximum(df["total_price"], 1.0), 0.0, 5.0
    )
    df["freight_per_kg"] = np.clip(
        df["total_freight"] / np.maximum(df["total_weight_g"] / 1000.0, 0.1), 0.0, 200.0
    )

    # 8. Estacionalidad y tiempo de compra
    ts = df["order_purchase_timestamp"]
    df["purchase_month"] = ts.dt.month.astype(int)
    df["month_sin"] = np.sin(2.0 * np.pi * df["purchase_month"] / 12.0)
    df["month_cos"] = np.cos(2.0 * np.pi * df["purchase_month"] / 12.0)
    df["purchase_dow"] = ts.dt.dayofweek.astype(int)
    df["purchase_hour"] = ts.dt.hour.astype(int)
    df["is_weekend"] = (df["purchase_dow"] >= 5).astype(int)

    # Placeholder neutral (se calcula con OOF Bayesiano sin leakage en train.py)
    df["route_late_rate"] = np.nan

    # Metadata útil para análisis / no usada como feature
    df["delivery_days"] = (
        df["order_delivered_customer_date"] - df["order_purchase_timestamp"]
    ).dt.total_seconds() / 86400.0

    df.attrs["state_coords"] = state_coords
    df.attrs["top_categories"] = top_cats
    return df.reset_index(drop=True)


def prepare_feature_matrix(
    df: pd.DataFrame,
    feature_columns: list[str] | None = None,
    top_categories: list[str] | None = None,
) -> pd.DataFrame:
    """Construye la matriz numérica determinística alineada para entrenamiento e inferencia."""
    work = df.copy()
    if top_categories is not None and "product_category" in work.columns:
        work["product_category"] = np.where(
            work["product_category"].isin(top_categories),
            work["product_category"],
            "other",
        )
    cat_df = pd.get_dummies(
        work[CATEGORICAL_FEATURES].fillna("other").astype(str),
        prefix=CATEGORICAL_FEATURES,
        drop_first=False,
        dtype=np.float32,
    )
    num_df = work[NUMERIC_FEATURES].astype(np.float32)
    X = pd.concat([num_df, cat_df], axis=1)

    if feature_columns is not None:
        X = X.reindex(columns=feature_columns, fill_value=0.0).astype(np.float32)
    return X


def build_rfm(orders_df, items_df, customers_df=None):
    """Construye la tabla RFM por cliente único (si se pasa customers_df)."""
    last_date = pd.to_datetime(orders_df["order_purchase_timestamp"]).max()
    merged = orders_df.merge(items_df, on="order_id")
    delivered = merged[merged["order_status"] == "delivered"].copy()
    delivered["order_purchase_timestamp"] = pd.to_datetime(delivered["order_purchase_timestamp"])
    delivered["total_value"] = delivered["price"] + delivered["freight_value"]

    if customers_df is not None:
        delivered = delivered.merge(
            customers_df[["customer_id", "customer_unique_id"]],
            on="customer_id",
            how="left",
        )
        group_col = "customer_unique_id"
    else:
        group_col = "customer_id"

    rfm = (
        delivered.groupby(group_col)
        .agg(
            recency=("order_purchase_timestamp", lambda x: (last_date - x.max()).days),
            frequency=("order_id", "nunique"),
            monetary=("total_value", "sum"),
        )
        .reset_index()
    )
    return rfm
