"""Entrenamiento y evaluación de modelos ML."""
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, precision_recall_curve, roc_auc_score

from config import MODELS_DIR


def train_delay_model(X, y, test_size=0.2, random_state=42):
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )
    model = RandomForestClassifier(
        n_estimators=200,
        class_weight="balanced",
        oob_score=True,
        random_state=random_state,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    # Selección del umbral óptimo de F1 sobre probabilidades OOB (sin leakage del test)
    oob_proba = model.oob_decision_function_[:, 1]
    valid = ~np.isnan(oob_proba)
    y_train_valid = y_train.iloc[valid] if hasattr(y_train, "iloc") else y_train[valid]
    prec, rec, thresholds = precision_recall_curve(y_train_valid, oob_proba[valid])
    f1_scores = 2 * prec[:-1] * rec[:-1] / np.clip(prec[:-1] + rec[:-1], 1e-9, None)
    best_threshold = float(thresholds[np.argmax(f1_scores)])

    y_proba = model.predict_proba(X_test)[:, 1]
    y_pred_default = (y_proba >= 0.5).astype(int)
    y_pred_tuned = (y_proba >= best_threshold).astype(int)

    print("ROC-AUC:", round(roc_auc_score(y_test, y_proba), 4))
    print("\n--- Threshold default (0.500) ---")
    print(classification_report(y_test, y_pred_default, digits=3))
    print(f"--- Threshold optimo OOB F1 ({best_threshold:.3f}) ---")
    print(classification_report(y_test, y_pred_tuned, digits=3))

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    artifact = {
        "model": model,
        "threshold": best_threshold,
        "features": list(X.columns),
    }
    joblib.dump(artifact, MODELS_DIR / "delay_model.pkl")
    print(f"Modelo guardado en: {MODELS_DIR / 'delay_model.pkl'}")

    return model, X_test, y_test, best_threshold
