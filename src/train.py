"""Entrenamiento, benchmark y artefacto enriquecido del modelo de retraso de entrega."""
import sys
import time
from pathlib import Path

import duckdb
import joblib
import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, train_test_split
from xgboost import DMatrix, XGBClassifier

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
if str(ROOT_DIR / "src") not in sys.path:
    sys.path.insert(0, str(ROOT_DIR / "src"))

from config import DUCKDB_PATH, MODELS_DIR
from features import (
    FEATURE_LABELS_ES,
    build_delay_features,
    format_feature_label_es,
    load_delay_dataset,
    prepare_feature_matrix,
)


def _compute_route_oof_smoothing(
    df_train: pd.DataFrame,
    y_train: np.ndarray,
    df_test: pd.DataFrame,
    smoothing_m: float = 30.0,
    n_splits: int = 5,
    random_state: int = 42,
):
    """Tasa histórica suavizada por ruta (seller_state -> customer_state) sin leakage."""
    prior = float(np.mean(y_train))
    route_train = (
        df_train["seller_state"].fillna("SP").astype(str)
        + "->"
        + df_train["customer_state"].fillna("SP").astype(str)
    ).values
    route_test = (
        df_test["seller_state"].fillna("SP").astype(str)
        + "->"
        + df_test["customer_state"].fillna("SP").astype(str)
    ).values

    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    oof_rate = np.full(len(df_train), prior, dtype=np.float32)

    for tr_idx, va_idx in skf.split(np.zeros(len(y_train)), y_train):
        tmp = pd.DataFrame({"r": route_train[tr_idx], "y": y_train[tr_idx]})
        stats = tmp.groupby("r")["y"].agg(["sum", "count"])
        smooth = (stats["sum"] + smoothing_m * prior) / (stats["count"] + smoothing_m)
        mapped = pd.Series(route_train[va_idx]).map(smooth).fillna(prior).values
        oof_rate[va_idx] = mapped.astype(np.float32)

    # Mapa final calculado solo en train para test y producción
    full_tmp = pd.DataFrame({"r": route_train, "y": y_train})
    full_stats = full_tmp.groupby("r")["y"].agg(["sum", "count"])
    full_smooth = (full_stats["sum"] + smoothing_m * prior) / (full_stats["count"] + smoothing_m)
    test_rate = pd.Series(route_test).map(full_smooth).fillna(prior).values.astype(np.float32)
    route_lookup = {str(k): round(float(v), 5) for k, v in full_smooth.items()}

    return oof_rate, test_rate, route_lookup, prior


def _best_f1_threshold(y_true: np.ndarray, y_proba: np.ndarray) -> float:
    prec, rec, thresholds = precision_recall_curve(y_true, y_proba)
    f1_scores = 2 * prec[:-1] * rec[:-1] / np.clip(prec[:-1] + rec[:-1], 1e-9, None)
    return float(thresholds[int(np.argmax(f1_scores))])


def _capture_metrics(y_true: np.ndarray, y_proba: np.ndarray):
    order = np.argsort(-y_proba)
    y_sorted = y_true[order]
    total_late = max(int(y_sorted.sum()), 1)
    n = len(y_sorted)
    top10 = max(1, int(round(0.10 * n)))
    top20 = max(1, int(round(0.20 * n)))
    cap10 = float(y_sorted[:top10].sum() / total_late)
    cap20 = float(y_sorted[:top20].sum() / total_late)
    base_rate = float(y_true.mean())
    lift20 = float((y_sorted[:top20].mean()) / max(base_rate, 1e-9))
    return cap10, cap20, lift20


def _build_decile_lift(y_true: np.ndarray, y_proba: np.ndarray) -> list[dict]:
    tmp = pd.DataFrame({"y": y_true, "p": y_proba})
    tmp = tmp.sort_values("p", ascending=False).reset_index(drop=True)
    tmp["decile"] = pd.qcut(tmp.index, 10, labels=list(range(1, 11))).astype(int)
    base_rate = float(tmp["y"].mean())
    total_late = max(float(tmp["y"].sum()), 1.0)
    rows = []
    cum_late = 0.0
    for d in range(1, 11):
        sub = tmp[tmp["decile"] == d]
        late_cnt = float(sub["y"].sum())
        cum_late += late_cnt
        late_rate = float(sub["y"].mean())
        rows.append(
            {
                "decile": d,
                "orders": int(len(sub)),
                "late_orders": int(late_cnt),
                "late_rate_pct": round(late_rate * 100.0, 2),
                "avg_proba_pct": round(float(sub["p"].mean()) * 100.0, 2),
                "cum_capture_pct": round(cum_late / total_late * 100.0, 2),
                "lift": round(late_rate / max(base_rate, 1e-9), 2),
            }
        )
    return rows


def _compute_global_shap(model, model_name: str, X_sample: pd.DataFrame):
    """Calcula SHAP global rápido usando pred_contribs nativo para XGBoost o TreeExplainer."""
    cols = list(X_sample.columns)
    if "XGBoost" in model_name:
        booster = model.get_booster()
        contribs = booster.predict(DMatrix(X_sample, feature_names=cols), pred_contribs=True)
        sv = contribs[:, :-1]
    else:
        explainer = shap.TreeExplainer(model)
        sv = explainer.shap_values(X_sample.astype(float), approximate=True, check_additivity=False)
        if isinstance(sv, list):
            sv = sv[1]
        elif getattr(sv, "ndim", 2) == 3:
            sv = sv[:, :, 1]

    mean_abs = np.abs(sv).mean(axis=0)
    order = np.argsort(-mean_abs)[:15]
    summary = []
    for idx in order:
        col = cols[idx]
        x_vals = X_sample[col].values.astype(float)
        s_vals = sv[:, idx].astype(float)
        corr = float(np.corrcoef(x_vals, s_vals)[0, 1]) if np.std(x_vals) > 1e-9 and np.std(s_vals) > 1e-9 else 0.0
        summary.append(
            {
                "feature": col,
                "label": format_feature_label_es(col),
                "mean_abs_shap": round(float(mean_abs[idx]), 5),
                "corr_direction": round(corr, 3),
            }
        )
    return sv, summary


def _query_business_stats(db_path: str) -> dict:
    con = duckdb.connect(str(db_path), read_only=True)
    row = con.execute("""
        SELECT
            ROUND(100.0 * AVG(CASE WHEN f.is_late AND r.review_score <= 2 THEN 1.0
                                   WHEN f.is_late THEN 0.0 END), 2) AS late_neg_review_pct,
            ROUND(100.0 * AVG(CASE WHEN NOT f.is_late AND r.review_score <= 2 THEN 1.0
                                   WHEN NOT f.is_late THEN 0.0 END), 2) AS ontime_neg_review_pct,
            ROUND(100.0 * SUM(CASE WHEN f.is_late AND r.review_score <= 2 THEN 1 ELSE 0 END)
                  / NULLIF(SUM(CASE WHEN f.is_late THEN 1 ELSE 0 END), 0), 2) AS late_neg_exact,
            ROUND(100.0 * SUM(CASE WHEN NOT f.is_late AND r.review_score <= 2 THEN 1 ELSE 0 END)
                  / NULLIF(SUM(CASE WHEN NOT f.is_late THEN 1 ELSE 0 END), 0), 2) AS ontime_neg_exact,
            ROUND(AVG(i.order_val), 2) AS avg_ticket,
            COUNT(DISTINCT f.order_id) AS delivered_orders
        FROM fact_orders f
        LEFT JOIN fact_reviews r ON f.order_id = r.order_id
        LEFT JOIN (
            SELECT order_id, SUM(total_value) AS order_val
            FROM fact_order_items GROUP BY 1
        ) i ON f.order_id = i.order_id
        WHERE f.order_status = 'delivered'
    """).fetchone()
    monthly = con.execute("""
        SELECT AVG(cnt) FROM (
            SELECT d.year, d.month, COUNT(DISTINCT f.order_id) AS cnt
            FROM fact_orders f
            JOIN dim_date d ON f.date_key = d.date_key
            WHERE f.order_status = 'delivered' AND d.year = 2018 AND d.month BETWEEN 1 AND 8
            GROUP BY 1, 2
        )
    """).fetchone()[0]
    con.close()
    late_neg = float(row[2] or 54.0)
    ontime_neg = float(row[3] or 9.2)
    return {
        "late_neg_review_pct": late_neg,
        "ontime_neg_review_pct": ontime_neg,
        "neg_review_multiplier": round(late_neg / max(ontime_neg, 0.1), 2),
        "avg_ticket": float(row[4] or 160.0),
        "delivered_orders": int(row[5] or 96478),
        "monthly_delivered_orders_2018": int(round(float(monthly or 6500))),
    }


def _evaluate_candidate(
    name: str,
    estimator_fn,
    X_train: pd.DataFrame,
    y_train: np.ndarray,
    X_test: pd.DataFrame,
    y_test: np.ndarray,
    random_state: int = 42,
):
    t0 = time.time()
    skf = StratifiedKFold(n_splits=3, shuffle=True, random_state=random_state)
    oof_proba = np.zeros(len(y_train), dtype=np.float64)

    for tr_idx, va_idx in skf.split(X_train, y_train):
        m = estimator_fn()
        m.fit(X_train.iloc[tr_idx], y_train[tr_idx])
        oof_proba[va_idx] = m.predict_proba(X_train.iloc[va_idx])[:, 1]

    best_thr = _best_f1_threshold(y_train, oof_proba)
    high_risk_thr = float(np.quantile(oof_proba, 0.90))

    # Entrenar modelo final en todo X_train
    model = estimator_fn()
    model.fit(X_train, y_train)
    y_proba = model.predict_proba(X_test)[:, 1]
    y_pred = (y_proba >= best_thr).astype(int)

    roc = float(roc_auc_score(y_test, y_proba))
    pr_auc = float(average_precision_score(y_test, y_proba))
    f1 = float(f1_score(y_test, y_pred))
    prec = float(precision_score(y_test, y_pred, zero_division=0))
    rec = float(recall_score(y_test, y_pred, zero_division=0))
    brier = float(brier_score_loss(y_test, y_proba))
    cap10, cap20, lift20 = _capture_metrics(y_test, y_proba)
    cm = confusion_matrix(y_test, y_pred)

    metrics = {
        "model": name,
        "roc_auc": round(roc, 4),
        "pr_auc": round(pr_auc, 4),
        "f1": round(f1, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "brier_score": round(brier, 4),
        "threshold": round(best_thr, 4),
        "high_risk_threshold": round(high_risk_thr, 4),
        "top10_capture_pct": round(cap10 * 100.0, 2),
        "top20_capture_pct": round(cap20 * 100.0, 2),
        "top20_lift": round(lift20, 2),
        "confusion_matrix": cm.tolist(),
        "train_seconds": round(time.time() - t0, 1),
    }
    print(
        f"[{name}] ROC-AUC={roc:.4f} | PR-AUC={pr_auc:.4f} | F1={f1:.4f} "
        f"(P={prec:.3f}, R={rec:.3f}) | Brier={brier:.4f} | "
        f"Top20% Cap={cap20*100:.1f}% (Lift {lift20:.2f}x) | {metrics['train_seconds']}s",
        flush=True,
    )
    return model, metrics, y_proba


def train_delay_model(
    df_or_X: pd.DataFrame,
    y=None,
    test_size: float = 0.2,
    random_state: int = 42,
    db_path: str = DUCKDB_PATH,
):
    """Entrena y compara 3 modelos sobre pedidos únicos con features pre-envío sin leakage."""
    # Compatibilidad con llamadas legacy (X, y)
    if y is not None and "order_id" not in df_or_X.columns:
        X = df_or_X
        y_arr = np.asarray(y, dtype=int)
        X_train, X_test, y_train, y_test = train_test_split(
            X, y_arr, test_size=test_size, random_state=random_state, stratify=y_arr
        )
        rf = RandomForestClassifier(
            n_estimators=200,
            class_weight="balanced",
            oob_score=True,
            random_state=random_state,
            n_jobs=-1,
        )
        rf.fit(X_train, y_train)
        thr = _best_f1_threshold(y_train, rf.oob_decision_function_[:, 1])
        return rf, X_test, y_test, thr

    df = df_or_X.copy()
    assert df["order_id"].is_unique, "df debe tener 1 fila única por order_id"
    y_all = df["is_late"].astype(int).values
    top_categories = df.attrs.get("top_categories") or sorted(df["product_category"].dropna().unique().tolist())
    state_coords = df.attrs.get("state_coords") or {}

    # Split estratificado a nivel de pedido
    idx_train, idx_test = train_test_split(
        np.arange(len(df)), test_size=test_size, random_state=random_state, stratify=y_all
    )
    df_train = df.iloc[idx_train].reset_index(drop=True)
    df_test = df.iloc[idx_test].reset_index(drop=True)
    y_train = y_all[idx_train]
    y_test = y_all[idx_test]

    # Route historical late rate suavizada (OOF dentro de train, mapa train->test)
    oof_route, test_route, route_lookup, base_rate = _compute_route_oof_smoothing(
        df_train, y_train, df_test, smoothing_m=30.0, n_splits=5, random_state=random_state
    )
    df_train["route_late_rate"] = oof_route
    df_test["route_late_rate"] = test_route

    X_train = prepare_feature_matrix(df_train, top_categories=top_categories)
    feature_cols = list(X_train.columns)
    X_test = prepare_feature_matrix(df_test, feature_columns=feature_cols, top_categories=top_categories)

    print(
        f"Dataset order-level: {len(df):,} pedidos | Train: {len(X_train):,} | Test: {len(X_test):,} | "
        f"Features: {len(feature_cols)} | Base rate retrasos: {base_rate*100:.2f}%",
        flush=True,
    )

    # Defaults por categoría para el simulador de Streamlit
    cat_defaults = {}
    for cat, sub in df_train.groupby("product_category"):
        cat_defaults[str(cat)] = {
            "price": round(float(sub["total_price"].median()), 2),
            "freight": round(float(sub["total_freight"].median()), 2),
            "weight_g": int(round(float(sub["total_weight_g"].median()))),
            "volume_cm3": int(round(float(sub["total_volume_cm3"].median()))),
            "estimated_days": int(round(float(sub["estimated_days"].median()))),
        }

    # Benchmark de 3 modelos
    candidates = [
        (
            "XGBoost (Hist)",
            lambda: XGBClassifier(
                n_estimators=350,
                max_depth=6,
                learning_rate=0.05,
                subsample=0.8,
                colsample_bytree=0.8,
                min_child_weight=15,
                reg_lambda=2.0,
                eval_metric="logloss",
                tree_method="hist",
                random_state=random_state,
                n_jobs=-1,
            ),
        ),
        (
            "HistGradientBoosting",
            lambda: HistGradientBoostingClassifier(
                max_iter=300,
                max_depth=6,
                learning_rate=0.05,
                min_samples_leaf=30,
                l2_regularization=1.0,
                random_state=random_state,
            ),
        ),
        (
            "RandomForest (Balanced)",
            lambda: RandomForestClassifier(
                n_estimators=140,
                max_depth=16,
                min_samples_leaf=8,
                class_weight="balanced_subsample",
                random_state=random_state,
                n_jobs=-1,
            ),
        ),
    ]

    results = []
    comparison = []
    for name, fn in candidates:
        m, met, y_proba = _evaluate_candidate(name, fn, X_train, y_train, X_test, y_test, random_state)
        results.append((name, m, met, y_proba))
        comparison.append(met)

    # Ganador por ROC-AUC (desempate por PR-AUC)
    results.sort(key=lambda r: (r[2]["roc_auc"], r[2]["pr_auc"]), reverse=True)
    best_name, best_model, best_metrics, best_proba = results[0]
    best_thr = best_metrics["threshold"]
    high_risk_thr = best_metrics["high_risk_threshold"]

    print(f"\n>>> Ganador: {best_name} | ROC-AUC={best_metrics['roc_auc']} | PR-AUC={best_metrics['pr_auc']} | F1={best_metrics['f1']}")
    print(classification_report(y_test, (best_proba >= best_thr).astype(int), digits=3))

    # Decile Lift Table
    decile_lift = _build_decile_lift(y_test, best_proba)

    # Global SHAP sobre muestra estratificada de 2,000 pedidos de test
    shap_n = min(2000, len(X_test))
    rng = np.random.default_rng(random_state)
    shap_idx = rng.choice(len(X_test), size=shap_n, replace=False)
    X_shap = X_test.iloc[shap_idx].reset_index(drop=True)
    _, global_shap = _compute_global_shap(best_model, best_name, X_shap)

    # Verificar latencia single-row SHAP
    t_single = time.time()
    _compute_global_shap(best_model, best_name, X_test.iloc[[0]])
    print(f"Single-row SHAP latency: {(time.time() - t_single)*1000:.1f} ms")

    business_stats = _query_business_stats(db_path)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    artifact = {
        "model": best_model,
        "model_name": best_name,
        "threshold": float(best_thr),
        "high_risk_threshold": float(high_risk_thr),
        "base_rate": float(base_rate),
        "features": feature_cols,
        "top_categories": top_categories,
        "feature_labels_es": {c: format_feature_label_es(c) for c in feature_cols},
        "route_late_rate": route_lookup,
        "state_coords": state_coords,
        "category_defaults": cat_defaults,
        "metrics": best_metrics,
        "model_comparison": comparison,
        "decile_lift": decile_lift,
        "global_shap": global_shap,
        "business_stats": business_stats,
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "feature_metadata": {
            "base_labels": FEATURE_LABELS_ES,
        },
    }
    out_path = MODELS_DIR / "delay_model.pkl"
    joblib.dump(artifact, out_path, compress=3)
    print(f"Artefacto enriquecido guardado en: {out_path} ({out_path.stat().st_size / 1e6:.2f} MB)")

    return best_model, X_test, y_test, best_thr, artifact


if __name__ == "__main__":
    orders, items, customers, sellers, products, geo, cat_trans = load_delay_dataset(DUCKDB_PATH)
    df_feat = build_delay_features(orders, items, customers, sellers, products, geo=geo, cat_trans=cat_trans)
    train_delay_model(df_feat, db_path=DUCKDB_PATH)
