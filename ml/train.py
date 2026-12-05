"""
ColdGuard AI Model Training, SHAP Calibration & Kaggle Validation Benchmark Pipeline.

Trains:
1. XGBoost Excursion Classifier (30-min ahead breach probability)
2. XGBoost Temperature Regressor (30-min ahead cabin temperature)
3. Isolation Forest Anomaly Detector (sensor fault / outlier gating)

Computes global SHAP feature importances via TreeExplainer and benchmarks against
external Kaggle cold-chain telemetry (data/external/kaggle_cold_chain_telemetry.csv)
if present, persisting results to ml/artifacts/benchmark_metrics.json.
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from datetime import datetime
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)
from sklearn.ensemble import IsolationForest
import xgboost as xgb
import ml.shap_patch  # Compatibility patch for XGBoost 3.x
import shap

from ml.generate_data import generate_coldchain_dataset
from ml.feature_builder import FEATURE_COLS, prepare_external_dataframe

DEFAULT_EXTERNAL_BENCHMARK_PATH = "data/external/kaggle_cold_chain_telemetry.csv"


def _parse_external_risk_label(series: pd.Series) -> np.ndarray:
    """Maps string/numeric Kaggle Risk Classification labels to binary excursion (1=risk, 0=normal)."""
    out = []
    for val in series:
        if pd.isna(val):
            out.append(0)
        elif isinstance(val, (int, float)):
            out.append(1 if float(val) > 0 else 0)
        else:
            s = str(val).strip().lower()
            is_risk = any(k in s for k in ["high", "critical", "moderate", "risk", "excursion", "alert", "1", "true", "yes"])
            if "low" in s or "normal" in s or "safe" in s or "no" in s:
                is_risk = False
            out.append(1 if is_risk else 0)
    return np.array(out, dtype=int)


def run_kaggle_benchmark(
    clf: xgb.XGBClassifier,
    reg: xgb.XGBRegressor,
    iso: IsolationForest,
    iso_features: list,
    external_csv_path: str = DEFAULT_EXTERNAL_BENCHMARK_PATH,
) -> dict:
    """
    Validates trained ColdGuard models against an external Kaggle cold-chain dataset
    when present at data/external/kaggle_cold_chain_telemetry.csv.
    """
    if not os.path.exists(external_csv_path):
        return {
            "status": "NOT_FOUND",
            "path_checked": external_csv_path,
            "note": "Place kaggle_cold_chain_telemetry.csv in data/external/ and re-run ml.train to benchmark against external Kaggle telemetry.",
        }

    raw_df = pd.read_csv(external_csv_path)
    features_df, meta = prepare_external_dataframe(raw_df, return_metadata=True)

    # Evaluate regressor on 1-step/short-horizon shifted temperature target if sequence length > 2
    if len(features_df) > 2:
        y_temp_actual = features_df["current_temp"].shift(-1).iloc[:-1].values
        X_reg_eval = features_df.iloc[:-1]
        y_temp_pred = reg.predict(X_reg_eval)
        ext_mae = float(mean_absolute_error(y_temp_actual, y_temp_pred))
        ext_rmse = float(np.sqrt(mean_squared_error(y_temp_actual, y_temp_pred)))
        ext_r2 = float(r2_score(y_temp_actual, y_temp_pred))
    else:
        ext_mae, ext_rmse, ext_r2 = 0.0, 0.0, 0.0

    # Anomaly detection rate & precision/recall if labels present
    iso_preds = np.where(iso.predict(features_df[iso_features]) == -1, 1, 0)
    ext_metrics = {
        "status": "BENCHMARKED",
        "path": external_csv_path,
        "rows_evaluated": int(len(features_df)),
        "regressor_mae_celsius": round(ext_mae, 4),
        "regressor_rmse_celsius": round(ext_rmse, 4),
        "regressor_r2": round(ext_r2, 4),
        "detected_anomaly_count": int(np.sum(iso_preds)),
        "detected_anomaly_rate": round(float(np.mean(iso_preds)), 4),
    }

    if meta.get("has_risk_label") and meta.get("external_risk_label") is not None:
        y_ext_true = _parse_external_risk_label(pd.Series(meta["external_risk_label"]))
        y_clf_pred = clf.predict(features_df)
        y_clf_proba = clf.predict_proba(features_df)[:, 1]
        ext_metrics["classifier_precision"] = round(float(precision_score(y_ext_true, y_clf_pred, zero_division=0)), 4)
        ext_metrics["classifier_recall"] = round(float(recall_score(y_ext_true, y_clf_pred, zero_division=0)), 4)
        ext_metrics["classifier_f1"] = round(float(f1_score(y_ext_true, y_clf_pred, zero_division=0)), 4)
        if len(np.unique(y_ext_true)) > 1:
            ext_metrics["classifier_roc_auc"] = round(float(roc_auc_score(y_ext_true, y_clf_proba)), 4)
        ext_metrics["anomaly_precision_vs_risk"] = round(float(precision_score(y_ext_true, iso_preds, zero_division=0)), 4)
        ext_metrics["anomaly_recall_vs_risk"] = round(float(recall_score(y_ext_true, iso_preds, zero_division=0)), 4)

    return ext_metrics


def train_and_evaluate(
    data_path: str = "ml/data/coldchain_readings.csv",
    artifacts_dir: str = "ml/artifacts",
    report_path: str = "ml/evaluation_report.json",
    benchmark_path: str = "ml/artifacts/benchmark_metrics.json",
    external_csv_path: str = DEFAULT_EXTERNAL_BENCHMARK_PATH,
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

    X_train, X_test, y_clf_train, y_clf_test, y_reg_train, y_reg_test, y_anom_train, y_anom_test = train_test_split(
        X, y_clf, y_reg, y_anomaly, test_size=0.25, random_state=42, stratify=y_clf
    )

    print(f"Train set: {X_train.shape[0]} samples | Test set: {X_test.shape[0]} samples")

    # 1. XGBoost Excursion Classifier
    print("\nTraining XGBoost Excursion Classifier...")
    clf = xgb.XGBClassifier(
        n_estimators=120,
        max_depth=5,
        learning_rate=0.08,
        subsample=0.85,
        colsample_bytree=0.85,
        scale_pos_weight=(len(y_clf_train) - sum(y_clf_train)) / max(1, sum(y_clf_train)),
        random_state=42,
        eval_metric="logloss",
    )
    clf.fit(X_train, y_clf_train)

    y_clf_pred = clf.predict(X_test)
    y_clf_proba = clf.predict_proba(X_test)[:, 1]

    clf_precision = float(precision_score(y_clf_test, y_clf_pred))
    clf_recall = float(recall_score(y_clf_test, y_clf_pred))
    clf_f1 = float(f1_score(y_clf_test, y_clf_pred))
    clf_roc_auc = float(roc_auc_score(y_clf_test, y_clf_proba))
    cm = confusion_matrix(y_clf_test, y_clf_pred).tolist()

    print(
        f"Classifier Metrics: Precision={clf_precision:.4f}, Recall={clf_recall:.4f}, F1={clf_f1:.4f}, ROC-AUC={clf_roc_auc:.4f}"
    )

    # 2. XGBoost Temperature Regressor
    print("\nTraining XGBoost Temperature Regressor...")
    reg = xgb.XGBRegressor(
        n_estimators=140,
        max_depth=5,
        learning_rate=0.07,
        subsample=0.85,
        colsample_bytree=0.85,
        random_state=42,
        eval_metric="rmse",
    )
    reg.fit(X_train, y_reg_train)

    y_reg_pred = reg.predict(X_test)
    mae = float(mean_absolute_error(y_reg_test, y_reg_pred))
    rmse = float(np.sqrt(mean_squared_error(y_reg_test, y_reg_pred)))
    r2 = float(r2_score(y_reg_test, y_reg_pred))

    print(f"Regressor Metrics: MAE={mae:.4f}°C, RMSE={rmse:.4f}°C, R2={r2:.4f}")

    # 3. Isolation Forest Anomaly Detector
    print("\nTraining Isolation Forest for Sensor Anomaly Detection...")
    iso_features = ["current_temp", "temp_rate_of_change", "sensor_jitter", "temp_rolling_std_15m"]
    iso = IsolationForest(
        n_estimators=100,
        contamination=0.10,
        random_state=42,
    )
    iso.fit(X_train[iso_features])

    iso_pred_raw = iso.predict(X_test[iso_features])
    iso_pred = np.where(iso_pred_raw == -1, 1, 0)
    iso_precision = float(precision_score(y_anom_test, iso_pred, zero_division=0))
    iso_recall = float(recall_score(y_anom_test, iso_pred, zero_division=0))
    iso_f1 = float(f1_score(y_anom_test, iso_pred, zero_division=0))

    print(f"Isolation Forest Metrics: Precision={iso_precision:.4f}, Recall={iso_recall:.4f}, F1={iso_f1:.4f}")

    # 4. SHAP Global Feature Importances
    print("\nComputing SHAP Explanations using TreeExplainer...")
    explainer = shap.TreeExplainer(clf)
    background_sample = X_train.sample(min(200, len(X_train)), random_state=42)
    shap_test_sample = X_test.sample(min(150, len(X_test)), random_state=42)
    shap_values = explainer.shap_values(shap_test_sample)

    if isinstance(shap_values, list):
        shap_vals_target = shap_values[1]
    else:
        shap_vals_target = shap_values

    mean_abs_shap = np.mean(np.abs(shap_vals_target), axis=0)
    shap_importance = {col: float(mean_abs_shap[idx]) for idx, col in enumerate(FEATURE_COLS)}
    shap_importance = dict(sorted(shap_importance.items(), key=lambda item: item[1], reverse=True))

    # 5. Save Artifacts
    joblib.dump(clf, os.path.join(artifacts_dir, "excursion_classifier.joblib"))
    joblib.dump(reg, os.path.join(artifacts_dir, "temp_regressor.joblib"))
    joblib.dump(iso, os.path.join(artifacts_dir, "isolation_forest.joblib"))
    joblib.dump(background_sample, os.path.join(artifacts_dir, "background_sample.joblib"))

    with open(os.path.join(artifacts_dir, "feature_names.json"), "w") as f:
        json.dump(
            {
                "feature_cols": FEATURE_COLS,
                "anomaly_feature_cols": iso_features,
            },
            f,
            indent=2,
        )

    # 6. Optional Kaggle External Validation Benchmark
    kaggle_benchmark = run_kaggle_benchmark(clf, reg, iso, iso_features, external_csv_path)

    # 7. Save Evaluation Report & Benchmark Metrics JSON
    report = {
        "generated_at": datetime.utcnow().isoformat(),
        "dataset_summary": {
            "total_samples": int(len(df)),
            "train_samples": int(len(X_train)),
            "test_samples": int(len(X_test)),
            "positive_excursion_rate": float(np.mean(y_clf)),
            "sensor_anomaly_rate": float(np.mean(y_anomaly)),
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
                "colsample_bytree": 0.85,
            },
        },
        "temperature_regressor": {
            "model_type": "XGBoost Regressor (30m ahead)",
            "mae_celsius": mae,
            "rmse_celsius": rmse,
            "r2_score": r2,
            "hyperparameters": {
                "n_estimators": 140,
                "max_depth": 5,
                "learning_rate": 0.07,
            },
        },
        "sensor_anomaly_detector": {
            "model_type": "Isolation Forest",
            "precision": iso_precision,
            "recall": iso_recall,
            "f1_score": iso_f1,
            "features_used": iso_features,
        },
        "shap_global_feature_importance": shap_importance,
    }

    benchmark_metrics = {
        "generated_at": report["generated_at"],
        "model_version": "ColdGuard-XGBoost-3.x-SHAP",
        "holdout_validation": {
            "test_samples": int(len(X_test)),
            "classifier_roc_auc": round(clf_roc_auc, 4),
            "classifier_f1": round(clf_f1, 4),
            "classifier_precision": round(clf_precision, 4),
            "classifier_recall": round(clf_recall, 4),
            "regressor_r2": round(r2, 4),
            "regressor_mae_celsius": round(mae, 4),
            "regressor_rmse_celsius": round(rmse, 4),
            "anomaly_precision": round(iso_precision, 4),
            "anomaly_recall": round(iso_recall, 4),
            "anomaly_f1": round(iso_f1, 4),
        },
        "kaggle_external_benchmark": kaggle_benchmark,
        "shap_global_feature_importance": shap_importance,
    }

    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)

    with open(benchmark_path, "w") as f:
        json.dump(benchmark_metrics, f, indent=2)

    print(f"\nSaved evaluation report -> {report_path}")
    print(f"Saved benchmark metrics -> {benchmark_path}")
    return benchmark_metrics


if __name__ == "__main__":
    train_and_evaluate()
