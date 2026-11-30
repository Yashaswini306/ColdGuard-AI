import pandas as pd
import numpy as np

COLUMN_ALIASES = {
    "temp": "current_temp",
    "temperature": "current_temp",
    "temp_c": "current_temp",
    "humidity": "current_humidity",
    "rh": "current_humidity",
    "humidity_pct": "current_humidity",
    "outside_temp": "ambient_temp",
    "ambient": "ambient_temp",
    "compressor": "compressor_load_pct",
    "door_opens": "door_open_events_last_hour",
    "min_temp": "product_min_temp",
    "max_temp": "product_max_temp",
    "duration": "transit_duration_hours",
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

def prepare_external_dataframe(raw_df: pd.DataFrame) -> pd.DataFrame:
    df = raw_df.copy()
    df.columns = [c.strip().lower() for c in df.columns]
    df = df.rename(columns={k: v for k, v in COLUMN_ALIASES.items() if k in df.columns})

    if "current_temp" not in df.columns:
        raise ValueError("Uploaded file must contain a temperature column (e.g. 'current_temp', 'temp', or 'temperature').")

    defaults = {
        "current_humidity": 65.0,
        "ambient_temp": 30.0,
        "compressor_load_pct": 60.0,
        "door_open_events_last_hour": 0.0,
        "product_min_temp": 2.0,
        "product_max_temp": 8.0,
    }
    for col, val in defaults.items():
        if col not in df.columns:
            df[col] = val

    if "transit_duration_hours" not in df.columns:
        df["transit_duration_hours"] = np.arange(len(df)) * 0.25

    df["temp_rate_of_change"] = df["current_temp"].diff().fillna(0.0)
    df["humidity_rate_of_change"] = df["current_humidity"].diff().fillna(0.0)
    df["temp_rolling_mean_15m"] = df["current_temp"].rolling(window=3, min_periods=1).mean()
    df["temp_rolling_std_15m"] = df["current_temp"].rolling(window=3, min_periods=1).std().fillna(0.0)
    df["temp_distance_to_max"] = df["product_max_temp"] - df["current_temp"]
    df["sensor_jitter"] = (df["current_temp"] - df["temp_rolling_mean_15m"]).abs()

    return df[FEATURE_COLS]