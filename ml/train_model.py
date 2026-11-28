import os
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    precision_score, recall_score, f1_score, roc_auc_score,
    confusion_matrix, mean_absolute_error, mean_squared_error, r2_score
)
from sklearn.ensemble import IsolationForest
import xgboost as xgb
import ml.shap_patch  # Compatibility patch for XGBoost 3.x
import shap

from ml.generate_data import generate_coldchain_dataset

FEATURE_COLS = [
    "current_temp",
    "current_humidity",
    "ambient_temp",
    "compressor_load_pct",
    "door_open_events_last_hour",
    "temp_rate_of_change",
    "humidity_rate_of_change",
    "temp_rolling_mean_15m",
    "temp_rolling_std_15m",
    "temp_distance_to_max",
    "sensor_jitter",
    "product_min_temp",
    "product_max_temp",
    "transit_duration_hours"
]

def train_and_evaluate(
    data_path="ml/data/coldchain_readings.csv",
    artifacts_dir="ml/artifacts",
    report_path="ml/evaluation_report.json"
):
    os.makedirs(artifacts_dir, exist_ok=True)

    if not os.path.exists(data_path):
        print(f"Data file not found at {data_path}. Generating synthetic dataset...")
        df = generate_coldchain_dataset(output_path=data_path)
    else:
        df = pd.read_csv(data_path)

    print(f"Loaded dataset: {df.shape[0]} samples, {df.shape[1]} columns.")

    X = df[FEATURE_COLS]
    y_clf = df["target_excursion_30m"]
    y_reg = df["target_temp_30m"]
    y_anomaly = df["is_sensor_anomaly"]

    # Stratified train/test split based on excursion label
    X_train, X_test, y_clf_train, y_clf_test, y_reg_train, y_reg_test, y_anom_train, y_anom_test = train_test_split(
        X, y_clf, y_reg, y_anomaly, test_size=0.25, random_state=42, stratify=y_clf
    )

    print(f"Train set: {X_train.shape[0]} samples | Test set: {X_test.shape[0]} samples")

    # 1. Train XGBoost Classifier for 30-min Excursion Probability
    print("\nTraining XGBoost Excursion Classifier...")
    clf = xgb.XGBClassifier(
        n_estimators=120,
        max_depth=5,
        learning_rate=0.08,
        subsample=0.85,
        colsample_bytree=0.85,
        scale_pos_weight=(len(y_clf_train) - sum(y_clf_train)) / max(1, sum(y_clf_train)),
        random_state=42,
        eval_metric="logloss"
    )
    clf.fit(X_train, y_clf_train)

    y_clf_pred = clf.predict(X_test)
    y_clf_proba = clf.predict_proba(X_test)[:, 1]

    clf_precision = float(precision_score(y_clf_test, y_clf_pred))
    clf_recall = float(recall_score(y_clf_test, y_clf_pred))
    clf_f1 = float(f1_score(y_clf_test, y_clf_pred))
    clf_roc_auc = float(roc_auc_score(y_clf_test, y_clf_proba))
    cm = confusion_matrix(y_clf_test, y_clf_pred).tolist()

    print(f"Classifier Metrics: Precision={clf_precision:.4f}, Recall={clf_recall:.4f}, F1={clf_f1:.4f}, ROC-AUC={clf_roc_auc:.4f}")

    # 2. Train XGBoost Regressor for 30-min Ahead Temperature
    print("\nTraining XGBoost Temperature Regressor...")
    reg = xgb.XGBRegressor(
        n_estimators=140,
        max_depth=5,
        learning_rate=0.07,
        subsample=0.85,
        colsample_bytree=0.85,
        random_state=42,
        eval_metric="rmse"
    )
    reg.fit(X_train, y_reg_train)

    y_reg_pred = reg.predict(X_test)
    mae = float(mean_absolute_error(y_reg_test, y_reg_pred))
    rmse = float(np.sqrt(mean_squared_error(y_reg_test, y_reg_pred)))
    r2 = float(r2_score(y_reg_test, y_reg_pred))

    print(f"Regressor Metrics: MAE={mae:.4f}°C, RMSE={rmse:.4f}°C, R2={r2:.4f}")

    # 3. Train Isolation Forest for Unsupervised Sensor Anomaly Detection
    print("\nTraining Isolation Forest for Sensor Anomaly Detection...")
    iso_features = ["current_temp", "temp_rate_of_change", "sensor_jitter", "temp_rolling_std_15m"]
    iso = IsolationForest(
        n_estimators=100,
        contamination=0.10,
        random_state=42
    )
    iso.fit(X_train[iso_features])

    iso_pred_raw = iso.predict(X_test[iso_features])
    iso_pred = np.where(iso_pred_raw == -1, 1, 0)
    iso_f1 = float(f1_score(y_anom_test, iso_pred, zero_division=0))
    iso_recall = float(recall_score(y_anom_test, iso_pred, zero_division=0))

    print(f"Isolation Forest Metrics: F1={iso_f1:.4f}, Recall={iso_recall:.4f}")

    # 4. Compute SHAP Values & Global Feature Importance
    print("\nComputing SHAP Explanations using TreeExplainer...")
    explainer = shap.TreeExplainer(clf)
    background_sample = X_train.sample(min(200, len(X_train)), random_state=42)
    shap_test_sample = X_test.sample(min(150, len(X_test)), random_state=42)
    shap_values = explainer.shap_values(shap_test_sample)

    if isinstance(shap_values, list):
        shap_vals_target = shap_values[1] # positive class excursion
    else:
        shap_vals_target = shap_values

    mean_abs_shap = np.mean(np.abs(shap_vals_target), axis=0)
    shap_importance = {
        col: float(mean_abs_shap[idx])
        for idx, col in enumerate(FEATURE_COLS)
    }
    # Sort descending
    shap_importance = dict(sorted(shap_importance.items(), key=lambda item: item[1], reverse=True))

    print("Top 5 SHAP Global Drivers for Excursion:")
    for k, v in list(shap_importance.items())[:5]:
        print(f"  - {k}: {v:.4f}")

    # 5. Save Artifacts
    clf_path = os.path.join(artifacts_dir, "excursion_classifier.joblib")
    reg_path = os.path.join(artifacts_dir, "temp_regressor.joblib")
    iso_path = os.path.join(artifacts_dir, "isolation_forest.joblib")
    features_path = os.path.join(artifacts_dir, "feature_names.json")
    background_path = os.path.join(artifacts_dir, "background_sample.joblib")

    joblib.dump(clf, clf_path)
    joblib.dump(reg, reg_path)
    joblib.dump(iso, iso_path)
    joblib.dump(background_sample, background_path)

    with open(features_path, "w") as f:
        json.dump({
            "feature_cols": FEATURE_COLS,
            "anomaly_feature_cols": iso_features
        }, f, indent=2)

    # 6. Generate Comprehensive Evaluation Report
    report = {
        "dataset_summary": {
            "total_samples": int(len(df)),
            "train_samples": int(len(X_train)),
            "test_samples": int(len(X_test)),
            "positive_excursion_rate": float(np.mean(y_clf)),
            "sensor_anomaly_rate": float(np.mean(y_anomaly))
        },
        "excursion_classifier": {
            "model_type": "XGBoost Classifier",
            "precision": clf_precision,
            "recall": clf_recall,
            "f1_score": clf_f1,
            "roc_auc": clf_roc_auc,
            "confusion_matrix": cm,
            "hyperparameters": {
                "n_estimators": 120,
                "max_depth": 5,
                "learning_rate": 0.08,
                "subsample": 0.85,
                "colsample_bytree": 0.85
            }
        },
        "temperature_regressor": {
            "model_type": "XGBoost Regressor (30m ahead)",
            "mae_celsius": mae,
            "rmse_celsius": rmse,
            "r2_score": r2,
            "hyperparameters": {
                "n_estimators": 140,
                "max_depth": 5,
                "learning_rate": 0.07
            }
        },
        "sensor_anomaly_detector": {
            "model_type": "Isolation Forest",
            "f1_score": iso_f1,
            "recall": iso_recall,
            "features_used": iso_features
        },
        "shap_global_feature_importance": shap_importance
    }

    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)

    print(f"\nAll models cleanly trained, serialized to {artifacts_dir}, and report saved to {report_path}!")
    return report

if __name__ == "__main__":
    train_and_evaluate()
