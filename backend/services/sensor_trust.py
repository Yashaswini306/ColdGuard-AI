from typing import List, Dict, Any, Optional
from datetime import datetime
import numpy as np

class SensorTrustEngine:
    """
    Uncertainty-Aware Sensor Trust Engine.
    Evaluates raw physical telemetry against physical plausibility, temporal continuity,
    reading stability, and statistical Isolation Forest outliers to produce a transparent
    health score, data quality status, and qualitative confidence reasons.
    """

    @staticmethod
    def evaluate_sensor_trust(
        current_reading: Dict[str, Any],
        recent_readings: List[Dict[str, Any]],
        isolation_score: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Evaluates sensor health and assigns trust status.
        Args:
            current_reading: dict with temperature, humidity, timestamp (datetime or ISO str), etc.
            recent_readings: list of previous readings sorted oldest to newest (up to 10 readings)
            isolation_score: anomaly score from Isolation Forest (-1 to 1)
        """
        reasons = []
        penalties = 0.0

        cur_temp = float(current_reading.get("temperature", 0.0))
        cur_hum = float(current_reading.get("humidity", 0.0))
        cur_time = current_reading.get("timestamp")
        if isinstance(cur_time, str):
            try:
                cur_time = datetime.fromisoformat(cur_time.replace("Z", "+00:00"))
            except Exception:
                cur_time = datetime.utcnow()
        elif not isinstance(cur_time, datetime):
            cur_time = datetime.utcnow()

        # 1. Physical Absolute Boundaries Check
        if cur_temp < -40.0 or cur_temp > 60.0:
            penalties += 50.0
            reasons.append(f"Temperature reading {cur_temp:.1f}°C violates physical domain boundaries (-40°C to 60°C).")

        if cur_hum < 0.0 or cur_hum > 100.0:
            penalties += 30.0
            reasons.append(f"Humidity reading {cur_hum:.1f}% violates physical saturation range (0% to 100%).")

        # 2. Temporal Latency / Missing Readings Check
        if recent_readings:
            last_reading = recent_readings[-1]
            last_time = last_reading.get("timestamp")
            if isinstance(last_time, str):
                try:
                    last_time = datetime.fromisoformat(last_time.replace("Z", "+00:00"))
                except Exception:
                    last_time = None

            if isinstance(last_time, datetime):
                # Calculate time delta in minutes
                delta_mins = abs((cur_time - last_time).total_seconds()) / 60.0
                if delta_mins > 10.0:
                    delay_penalty = min(40.0, 15.0 + (delta_mins - 10.0) * 2.0)
                    penalties += delay_penalty
                    reasons.append(f"Telemetry latency breach: {delta_mins:.1f} minutes gap exceeds maximum 10-min SLA.")

            # 3. Impossible Thermal Slope Check (> 4.0°C / minute without door opening)
            last_temp = float(last_reading.get("temperature", cur_temp))
            delta_mins = max(1.0, abs((cur_time - last_time).total_seconds()) / 60.0) if (isinstance(last_time, datetime)) else 1.0
            temp_rate_per_min = abs(cur_temp - last_temp) / delta_mins

            door_open = current_reading.get("door_open_events_last_hour", 0) > 0
            if temp_rate_per_min > 4.0 and not door_open:
                penalties += 45.0
                reasons.append(
                    f"Thermodynamic rate violation: sudden shift of {temp_rate_per_min:.2f}°C/min without door-open event."
                )
            elif temp_rate_per_min > 2.5 and not door_open:
                penalties += 20.0
                reasons.append(f"Elevated thermal acceleration (+{temp_rate_per_min:.2f}°C/min) detected.")

        # 4. Frozen / Stuck Sensor Detection (Variance ~ 0 across last N readings)
        if len(recent_readings) >= 4:
            all_temps = [float(r.get("temperature", 0.0)) for r in recent_readings[-4:]] + [cur_temp]
            temp_variance = float(np.var(all_temps))
            if temp_variance < 0.0001:
                penalties += 40.0
                reasons.append(
                    f"Frozen sensor failure: {len(all_temps)} consecutive identical readings at {cur_temp:.2f}°C."
                )

        # 5. Isolation Forest Statistical Outlier Check
        if isolation_score is not None and isolation_score < 0:
            penalties += 25.0
            reasons.append("Multi-dimensional feature vector flagged as statistical outlier by Isolation Forest.")

        # Calculate final health score (0 - 100)
        sensor_health_score = max(0.0, min(100.0, 100.0 - penalties))

        # Qualitative Data Quality Status
        if sensor_health_score >= 85.0:
            data_quality_status = "TRUSTED"
            prediction_confidence = "HIGH"
        elif sensor_health_score >= 50.0:
            data_quality_status = "DEGRADED"
            prediction_confidence = "MEDIUM"
        else:
            data_quality_status = "UNRELIABLE"
            prediction_confidence = "LOW"

        if not reasons:
            reasons.append("Nominal sensor telemetry within thermal and temporal tolerances.")

        return {
            "sensor_health_score": round(sensor_health_score, 1),
            "data_quality_status": data_quality_status,
            "prediction_confidence": prediction_confidence,
            "reasons": reasons,
            "penalties_applied": round(penalties, 1),
            "reading_count_analyzed": len(recent_readings) + 1
        }
