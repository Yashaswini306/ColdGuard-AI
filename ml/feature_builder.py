"""
Feature Engineering & External Kaggle Cold-Chain Dataset Auto-Mapper.

Supports auto-mapping columns from Kaggle cold-chain / logistics telemetry CSVs/XLSX:
- IoT Temperature / iot_temperature / Temperature / temp / temp_c -> current_temp
- humidity / relative_humidity / rh / humidity_pct -> current_humidity
- Vehicle GPS Latitude / latitude / lat -> gps_lat
- Vehicle GPS Longitude / longitude / lon / lng -> gps_lng
- Timestamp / timestamp / datetime / date -> timestamp
- Risk Classification / risk_classification / risk -> external_risk_label
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, Any
from ml.kinetics import resolve_cargo_profile

COLUMN_ALIASES = {
    # Temperature aliases
    "iot temperature": "current_temp",
    "iot_temperature": "current_temp",
    "temperature": "current_temp",
    "temp": "current_temp",
    "temp_c": "current_temp",
    "cabin_temp": "current_temp",
    "cargo_temp": "current_temp",
    "sensor_temp": "current_temp",
    # Humidity aliases
    "humidity": "current_humidity",
    "relative_humidity": "current_humidity",
    "rh": "current_humidity",
    "humidity_pct": "current_humidity",
    "iot humidity": "current_humidity",
    "iot_humidity": "current_humidity",
    # Ambient temperature aliases
    "outside_temp": "ambient_temp",
    "ambient": "ambient_temp",
    "ambient temperature": "ambient_temp",
    "ambient_temperature": "ambient_temp",
    "weather_temp": "ambient_temp",
    # Compressor & Door aliases
    "compressor": "compressor_load_pct",
    "compressor_load": "compressor_load_pct",
    "door_opens": "door_open_events_last_hour",
    "door_open": "door_open_events_last_hour",
    "door_status": "door_open_events_last_hour",
    # Bounds & duration
    "min_temp": "product_min_temp",
    "max_temp": "product_max_temp",
    "duration": "transit_duration_hours",
    # GPS & Timestamp & Labels (Kaggle logistics datasets)
    "vehicle gps latitude": "gps_lat",
    "vehicle_gps_latitude": "gps_lat",
    "latitude": "gps_lat",
    "lat": "gps_lat",
    "vehicle gps longitude": "gps_lng",
    "vehicle_gps_longitude": "gps_lng",
    "longitude": "gps_lng",
    "lng": "gps_lng",
    "lon": "gps_lng",
    "timestamp": "timestamp",
    "date": "timestamp",
    "datetime": "timestamp",
    "time": "timestamp",
    "risk classification": "external_risk_label",
    "risk_classification": "external_risk_label",
    "risk_label": "external_risk_label",
    "excursion": "external_risk_label",
}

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
    "transit_duration_hours",
]


def normalize_external_columns(raw_df: pd.DataFrame) -> pd.DataFrame:
    df = raw_df.copy()
    normalized_cols = []
    seen = {}
    for c in df.columns:
        clean = str(c).strip().lower().replace("-", " ")
        mapped = COLUMN_ALIASES.get(clean, clean.replace(" ", "_"))
        if mapped in seen:
            mapped = f"{mapped}_{seen[mapped]}"
        seen[mapped] = seen.get(mapped, 0) + 1
        normalized_cols.append(mapped)
    df.columns = normalized_cols
    return df


def prepare_external_dataframe(
    raw_df: pd.DataFrame,
    cargo_profile: Optional[str] = None,
    return_metadata: bool = False,
) -> Any:
    df = normalize_external_columns(raw_df)

    if "current_temp" not in df.columns:
        temp_candidates = [
            c
            for c in df.columns
            if "temp" in c and "ambient" not in c and "min" not in c and "max" not in c
        ]
        if temp_candidates:
            df["current_temp"] = pd.to_numeric(df[temp_candidates[0]], errors="coerce")
        else:
            raise ValueError(
                "Uploaded file must contain a temperature column (e.g. 'IoT Temperature', 'Temperature', 'temp', or 'current_temp')."
            )

    df["current_temp"] = pd.to_numeric(df["current_temp"], errors="coerce")
    df = df.dropna(subset=["current_temp"]).reset_index(drop=True)
    if df.empty:
        raise ValueError("Uploaded dataset contains no valid numeric temperature rows.")

    prof = resolve_cargo_profile(cargo_profile) if cargo_profile else None

    defaults = {
        "current_humidity": 65.0,
        "ambient_temp": 30.0,
        "compressor_load_pct": 60.0,
        "door_open_events_last_hour": 0.0,
        "product_min_temp": prof["min_temp"] if prof else 2.0,
        "product_max_temp": prof["max_temp"] if prof else 8.0,
    }
    for col, val in defaults.items():
        if col not in df.columns:
            df[col] = val
        else:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(val)

    if prof is not None:
        df["product_min_temp"] = float(prof["min_temp"])
        df["product_max_temp"] = float(prof["max_temp"])

    if "transit_duration_hours" not in df.columns:
        if "timestamp" in df.columns:
            parsed_ts = pd.to_datetime(df["timestamp"], errors="coerce")
            if parsed_ts.notna().sum() >= 2:
                start_ts = parsed_ts.dropna().iloc[0]
                df["transit_duration_hours"] = (
                    (parsed_ts - start_ts).dt.total_seconds().fillna(0.0).clip(lower=0.0) / 3600.0
                )
            else:
                df["transit_duration_hours"] = np.arange(len(df)) * 0.25
        else:
            df["transit_duration_hours"] = np.arange(len(df)) * 0.25
    else:
        df["transit_duration_hours"] = pd.to_numeric(df["transit_duration_hours"], errors="coerce").fillna(0.0)

    df["temp_rate_of_change"] = df["current_temp"].diff().fillna(0.0)
    df["humidity_rate_of_change"] = df["current_humidity"].diff().fillna(0.0)
    df["temp_rolling_mean_15m"] = df["current_temp"].rolling(window=3, min_periods=1).mean()
    df["temp_rolling_std_15m"] = df["current_temp"].rolling(window=3, min_periods=1).std().fillna(0.0)
    df["temp_distance_to_max"] = df["product_max_temp"] - df["current_temp"]
    df["sensor_jitter"] = (df["current_temp"] - df["temp_rolling_mean_15m"]).abs()

    if return_metadata:
        meta = {
            "has_gps": "gps_lat" in df.columns and "gps_lng" in df.columns,
            "has_timestamp": "timestamp" in df.columns,
            "has_risk_label": "external_risk_label" in df.columns,
            "gps_lat": pd.to_numeric(df["gps_lat"], errors="coerce").tolist() if "gps_lat" in df.columns else None,
            "gps_lng": pd.to_numeric(df["gps_lng"], errors="coerce").tolist() if "gps_lng" in df.columns else None,
            "timestamps": df["timestamp"].astype(str).tolist() if "timestamp" in df.columns else None,
            "external_risk_label": df["external_risk_label"].tolist() if "external_risk_label" in df.columns else None,
        }
        return df[FEATURE_COLS], meta

    return df[FEATURE_COLS]
