import os
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

# Product profile constants
PRODUCTS = {
    "Strawberries": {"min_temp": 0.0, "max_temp": 4.0, "optimal": 1.0, "humidity": 92.0},
    "Mangoes": {"min_temp": 10.0, "max_temp": 13.0, "optimal": 12.0, "humidity": 88.0},
    "Dairy": {"min_temp": 1.0, "max_temp": 4.0, "optimal": 2.0, "humidity": 70.0}
}

def generate_coldchain_dataset(output_path="ml/data/coldchain_readings.csv", num_trips=120, steps_per_trip=60):
    """
    Generates realistic sensor time-series simulating:
    - Normal transit with reefer thermal cycling
    - Compressor degradation / coolant leak
    - Door open events (brief spikes and prolonged unclosed door)
    - Sensor faults (frozen stuck values, noisy jitter, wild drop/spikes)
    Each step represents 1 minute intervals.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    np.random.seed(42)

    records = []
    base_time = datetime(2026, 11, 1, 6, 0, 0)

    for trip_id in range(num_trips):
        prod_name = np.random.choice(list(PRODUCTS.keys()), p=[0.4, 0.3, 0.3])
        spec = PRODUCTS[prod_name]
        min_temp = spec["min_temp"]
        max_temp = spec["max_temp"]
        optimal_temp = spec["optimal"]
        nominal_humidity = spec["humidity"]

        # Scenario selection
        # 0: Normal safe transit (50%)
        # 1: Reefer degradation (20%)
        # 2: Door opening excursion (15%)
        # 3: Sensor anomaly / fault (15%)
        scenario = np.random.choice([0, 1, 2, 3], p=[0.50, 0.20, 0.15, 0.15])

        current_temp = optimal_temp + np.random.normal(0, 0.3)
        current_humidity = nominal_humidity + np.random.normal(0, 2.0)
        ambient_temp = 26.0 + np.random.uniform(0, 8.0) # Bengaluru/Mysuru daytime ambient 26-34°C
        compressor_load = np.random.uniform(50.0, 70.0)
        door_open_count = 0
        trip_start = base_time + timedelta(hours=trip_id * 2)

        # Pre-generate time series for this trip
        temp_series = []
        hum_series = []
        ambient_series = []
        compressor_series = []
        door_series = []
        anomaly_flags = []

        is_frozen = False
        frozen_val = None

        for t in range(steps_per_trip + 30): # extra 30 steps for 30m forward label
            # Ambient diurnal/progress variation
            amb = ambient_temp + np.sin(t / 15.0) * 1.5 + np.random.normal(0, 0.2)
            ambient_series.append(amb)

            if scenario == 0:
                # Normal thermal cycling: minor compressor hysteresis
                hysteresis = np.sin(t / 8.0) * 0.4
                current_temp = optimal_temp + hysteresis + np.random.normal(0, 0.08)
                current_humidity = nominal_humidity + np.random.normal(0, 0.8)
                compressor_load = 55.0 + np.sin(t / 8.0) * 15.0
                is_anomaly = 0

            elif scenario == 1:
                # Degrading reefer: compressor fails progressively
                decay_start = 15
                if t >= decay_start:
                    slope = 0.06 + (t - decay_start) * 0.0015
                    current_temp += slope + np.random.normal(0, 0.05)
                    compressor_load = min(100.0, compressor_load + 0.8)
                    current_humidity -= 0.1
                else:
                    current_temp = optimal_temp + np.random.normal(0, 0.1)
                is_anomaly = 0

            elif scenario == 2:
                # Door open events
                if 20 <= t <= 25 or 45 <= t <= 48:
                    door_open_count += 1
                    # Sudden air exchange with hot outside ambient
                    current_temp += 0.45 * (amb - current_temp) * 0.15 + np.random.normal(0, 0.1)
                    current_humidity += 2.0
                    compressor_load = 100.0
                else:
                    # Slow cooling recovery if doors closed
                    current_temp = max(optimal_temp - 0.2, current_temp - 0.08 + np.random.normal(0, 0.05))
                    compressor_load = max(60.0, compressor_load - 1.0)
                is_anomaly = 0

            elif scenario == 3:
                # Sensor faults
                fault_type = trip_id % 3
                if fault_type == 0 and t >= 20: # Frozen sensor
                    if not is_frozen:
                        frozen_val = current_temp
                        is_frozen = True
                    current_temp = frozen_val
                    is_anomaly = 1
                elif fault_type == 1 and 25 <= t <= 30: # Wild transient spike
                    current_temp = 45.0 + np.random.normal(0, 2.0)
                    is_anomaly = 1
                elif fault_type == 2 and t >= 15: # Extreme jitter / noise
                    current_temp = optimal_temp + np.random.normal(0, 3.5)
                    is_anomaly = 1
                else:
                    current_temp = optimal_temp + np.random.normal(0, 0.1)
                    is_anomaly = 0

            temp_series.append(current_temp)
            hum_series.append(current_humidity)
            compressor_series.append(compressor_load)
            door_series.append(door_open_count)
            anomaly_flags.append(is_anomaly)

        # Now compute rolling and rate of change features for each minute up to steps_per_trip
        for t in range(5, steps_per_trip):
            window_t = temp_series[max(0, t - 5):t + 1]
            window_h = hum_series[max(0, t - 5):t + 1]
            window_15 = temp_series[max(0, t - 15):t + 1]

            temp_roc = (window_t[-1] - window_t[0]) / max(1, len(window_t) - 1)
            hum_roc = (window_h[-1] - window_h[0]) / max(1, len(window_h) - 1)
            rolling_mean_15 = float(np.mean(window_15))
            rolling_std_15 = float(np.std(window_15))
            sensor_jitter = float(np.std(window_t))

            # Future target in 30 minutes
            target_temp_30m = temp_series[t + 30]
            target_excursion_30m = 1 if (target_temp_30m > max_temp or target_temp_30m < min_temp) else 0

            record = {
                "trip_id": trip_id,
                "timestamp": trip_start + timedelta(minutes=t),
                "product_name": prod_name,
                "product_min_temp": min_temp,
                "product_max_temp": max_temp,
                "optimal_temp": optimal_temp,
                "current_temp": round(temp_series[t], 3),
                "current_humidity": round(hum_series[t], 2),
                "ambient_temp": round(ambient_series[t], 2),
                "compressor_load_pct": round(compressor_series[t], 1),
                "door_open_events_last_hour": door_series[t],
                "temp_rate_of_change": round(temp_roc, 4),
                "humidity_rate_of_change": round(hum_roc, 4),
                "temp_rolling_mean_15m": round(rolling_mean_15, 3),
                "temp_rolling_std_15m": round(rolling_std_15, 4),
                "temp_distance_to_max": round(max_temp - temp_series[t], 3),
                "sensor_jitter": round(sensor_jitter, 4),
                "transit_duration_hours": round(t / 60.0, 2),
                "is_sensor_anomaly": anomaly_flags[t],
                "target_temp_30m": round(target_temp_30m, 3),
                "target_excursion_30m": target_excursion_30m
            }
            records.append(record)

    df = pd.DataFrame(records)
    df.to_csv(output_path, index=False)
    print(f"Synthesized dataset with {len(df)} rows across {num_trips} trips saved to {output_path}")
    print("Class distribution target_excursion_30m:")
    print(df["target_excursion_30m"].value_counts(normalize=True))
    print("Sensor anomalies count:")
    print(df["is_sensor_anomaly"].value_counts())
    return df

if __name__ == "__main__":
    generate_coldchain_dataset()
