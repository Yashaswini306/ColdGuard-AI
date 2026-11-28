import os
import json
import joblib
import numpy as np
import pandas as pd
import ml.shap_patch  # Compatibility patch for XGBoost 3.x
import shap

class ColdGuardPredictor:
    _instance = None

    def __new__(cls, artifacts_dir="ml/artifacts"):
        if cls._instance is None:
            cls._instance = super(ColdGuardPredictor, cls).__new__(cls)
            cls._instance.initialized = False
        return cls._instance

    def __init__(self, artifacts_dir="ml/artifacts"):
        if getattr(self, "initialized", False):
            return

        self.artifacts_dir = artifacts_dir
        self.clf = None
        self.reg = None
        self.iso = None
        self.feature_cols = []
        self.iso_features = []
        self.explainer = None
        self.load_models()
        self.initialized = True

    def load_models(self):
        clf_path = os.path.join(self.artifacts_dir, "excursion_classifier.joblib")
        reg_path = os.path.join(self.artifacts_dir, "temp_regressor.joblib")
        iso_path = os.path.join(self.artifacts_dir, "isolation_forest.joblib")
        features_path = os.path.join(self.artifacts_dir, "feature_names.json")

        if not all(os.path.exists(p) for p in [clf_path, reg_path, iso_path, features_path]):
            raise FileNotFoundError(f"Model artifacts not fully found in {self.artifacts_dir}. Please run train_model.py first.")

        self.clf = joblib.load(clf_path)
        self.reg = joblib.load(reg_path)
        self.iso = joblib.load(iso_path)

        with open(features_path, "r") as f:
            meta = json.load(f)
            self.feature_cols = meta["feature_cols"]
            self.iso_features = meta.get("anomaly_feature_cols", ["current_temp", "temp_rate_of_change", "sensor_jitter", "temp_rolling_std_15m"])

        # Initialize SHAP TreeExplainer for fast tree-based local explanation
        self.explainer = shap.TreeExplainer(self.clf)
        print("ColdGuardPredictor: All models and SHAP explainer loaded successfully.")

    def prepare_feature_row(self, data: dict) -> pd.DataFrame:
        row = {}
        for col in self.feature_cols:
            if col in data:
                row[col] = float(data[col])
            else:
                # Fallback inferences
                if col == "temp_distance_to_max":
                    max_t = data.get("product_max_temp", 4.0)
                    cur_t = data.get("current_temp", 2.0)
                    row[col] = float(max_t - cur_t)
                elif col == "temp_rolling_mean_15m":
                    row[col] = float(data.get("current_temp", 2.0))
                elif col == "temp_rolling_std_15m":
                    row[col] = float(data.get("sensor_jitter", 0.05))
                elif col == "ambient_temp":
                    row[col] = 28.0
                elif col == "compressor_load_pct":
                    row[col] = 65.0
                elif col == "door_open_events_last_hour":
                    row[col] = 0.0
                elif col == "humidity_rate_of_change":
                    row[col] = 0.0
                elif col == "transit_duration_hours":
                    row[col] = 1.0
                elif col == "product_min_temp":
                    row[col] = 0.0
                elif col == "product_max_temp":
                    row[col] = 4.0
                else:
                    row[col] = 0.0

        return pd.DataFrame([row], columns=self.feature_cols)

    def predict(self, input_data: dict) -> dict:
        """
        Full inference pass:
        - Predicts temperature 30m ahead
        - Predicts excursion probability in 30m
        - Calculates minutes to threshold
        - Flags sensor anomalies & epistemic uncertainty
        - Computes SHAP contributions for the top features
        """
        X = self.prepare_feature_row(input_data)

        # 1. Anomaly detection via Isolation Forest & physical heuristics
        iso_X = X[self.iso_features]
        iso_score = float(self.iso.decision_function(iso_X)[0])
        is_iso_anomaly = bool(self.iso.predict(iso_X)[0] == -1)

        cur_temp = float(input_data.get("current_temp", 2.0))
        max_temp = float(input_data.get("product_max_temp", 4.0))
        min_temp = float(input_data.get("product_min_temp", 0.0))
        rate_of_change = float(input_data.get("temp_rate_of_change", 0.0))
        jitter = float(input_data.get("sensor_reading_jitter", input_data.get("sensor_jitter", 0.05)))

        # Physical heuristic check
        physical_fault = False
        if cur_temp > 55.0 or cur_temp < -40.0:
            physical_fault = True
        if abs(rate_of_change) > 3.5 and input_data.get("door_open_events_last_hour", 0) == 0:
            physical_fault = True
        if jitter > 2.5:
            physical_fault = True

        sensor_anomaly = is_iso_anomaly or physical_fault

        # 2. Temperature regression (30 mins forward)
        pred_temp_30m = float(self.reg.predict(X)[0])

        # 3. Excursion classification (30 mins forward)
        proba_excursion = float(self.clf.predict_proba(X)[0][1])

        # 4. Minutes to threshold calculation
        minutes_to_threshold = None
        if cur_temp >= max_temp:
            minutes_to_threshold = 0.0
        elif cur_temp <= min_temp:
            minutes_to_threshold = 0.0
        elif rate_of_change > 0.005:
            # Positive heating drift towards max_temp
            minutes_to_threshold = round((max_temp - cur_temp) / rate_of_change, 1)
        elif rate_of_change < -0.005:
            # Negative freezing drift towards min_temp
            minutes_to_threshold = round((cur_temp - min_temp) / abs(rate_of_change), 1)

        # 5. Risk level determination
        if cur_temp > max_temp or proba_excursion >= 0.75 or (minutes_to_threshold is not None and minutes_to_threshold <= 15):
            risk_level = "CRITICAL"
        elif proba_excursion >= 0.50 or (minutes_to_threshold is not None and minutes_to_threshold <= 30):
            risk_level = "HIGH"
        elif proba_excursion >= 0.25 or (minutes_to_threshold is not None and minutes_to_threshold <= 60):
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"

        # 6. Uncertainty quantification
        uncertainty_reason = None
        if physical_fault:
            confidence = 0.60
            uncertainty_reason = "Sensor physical telemetry violation (impossible rate of change or extreme jump detected)"
        elif is_iso_anomaly:
            confidence = 0.72
            uncertainty_reason = "Out-of-distribution sensor profile flagged by Isolation Forest"
        elif 0.40 <= proba_excursion <= 0.60:
            confidence = 0.82
            uncertainty_reason = "Aleatoric uncertainty: Borderline thermal threshold with active compressor hysteresis"
        else:
            confidence = 0.95
            uncertainty_reason = "Nominal thermal reading; high confidence prediction"

        # 7. Real SHAP Feature Contributions for this prediction
        shap_values = self.explainer.shap_values(X)
        if isinstance(shap_values, list):
            sv = shap_values[1][0] # class 1 excursion
        else:
            sv = shap_values[0]

        # Map to feature names and sort top contributors
        shap_dict = {}
        for col, val in zip(self.feature_cols, sv):
            shap_dict[col] = round(float(val), 4)

        # Extract top 5 most impactful features by absolute SHAP value
        sorted_top_factors = dict(sorted(shap_dict.items(), key=lambda item: abs(item[1]), reverse=True)[:5])

        return {
            "excursion_probability": round(proba_excursion, 4),
            "predicted_temp_30m": round(pred_temp_30m, 2),
            "minutes_to_threshold": minutes_to_threshold,
            "risk_level": risk_level,
            "confidence_level": confidence,
            "uncertainty_reason": uncertainty_reason,
            "sensor_anomaly": sensor_anomaly,
            "isolation_score": round(iso_score, 4),
            "shap_factors": sorted_top_factors
        }

# Global singleton helper
_predictor_instance = None

def get_predictor():
    global _predictor_instance
    if _predictor_instance is None:
        _predictor_instance = ColdGuardPredictor()
    return _predictor_instance
