import asyncio
import json
import random
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models import (
    Shipment, Product, SensorReading, Prediction, ProductConditionHistory,
    Alert, ColdStorageFacility, InterventionRecommendation
)
from backend.services.sensor_trust import SensorTrustEngine
from backend.services.dpcb_engine import DPCBEngine
from backend.services.rescue_engine import RescueEngine
from ml.predictor import get_predictor

# Coordinates along Bengaluru -> Mysuru expressway corridor
WAYPOINTS = [
    {"name": "Bengaluru Origin", "lat": 12.9716, "lng": 77.5946},
    {"name": "Kengeri Junction", "lat": 12.8980, "lng": 77.4820},
    {"name": "Bidadi Industrial Hub", "lat": 12.8016, "lng": 77.3828},
    {"name": "Ramanagara Pass", "lat": 12.7209, "lng": 77.2799},
    {"name": "Channapatna Bypass", "lat": 12.6518, "lng": 77.2089},
    {"name": "Maddur Transit Area", "lat": 12.5844, "lng": 77.0450},
    {"name": "Mandya Agro Belt", "lat": 12.5218, "lng": 76.8951},
    {"name": "Srirangapatna Gate", "lat": 12.4181, "lng": 76.6947},
    {"name": "Mysuru Destination", "lat": 12.2958, "lng": 76.6394}
]

class CorridorSimulator:
    def __init__(self):
        self.is_running = False
        self._task: Optional[asyncio.Task] = None
        self.tick_counter = 0
        self.fault_injections: Dict[str, str] = {} # shipment_code -> "TEMP_CREEP", "SENSOR_FREEZE", "DOOR_OPEN", "SPIKE"

    def inject_fault(self, tracking_code: str, fault_type: str):
        self.fault_injections[tracking_code] = fault_type

    def clear_fault(self, tracking_code: str):
        if tracking_code in self.fault_injections:
            del self.fault_injections[tracking_code]

    def advance_waypoint(self, current_lat: float, current_lng: float, step_size: float = 0.015):
        """
        Moves coordinates incrementally from Bengaluru towards Mysuru along waypoints.
        """
        # Find closest waypoint
        closest_idx = 0
        min_dist = float("inf")
        for i, wp in enumerate(WAYPOINTS):
            d = (current_lat - wp["lat"])**2 + (current_lng - wp["lng"])**2
            if d < min_dist:
                min_dist = d
                closest_idx = i

        next_idx = min(len(WAYPOINTS) - 1, closest_idx + 1)
        target = WAYPOINTS[next_idx]

        dlat = target["lat"] - current_lat
        dlng = target["lng"] - current_lng
        dist = (dlat**2 + dlng**2)**0.5

        if dist < 0.005:
            # Reached next waypoint, target next
            next_idx = min(len(WAYPOINTS) - 1, next_idx + 1)
            target = WAYPOINTS[next_idx]
            dlat = target["lat"] - current_lat
            dlng = target["lng"] - current_lng
            dist = max(0.0001, (dlat**2 + dlng**2)**0.5)

        norm_lat = (dlat / dist) * min(step_size, dist)
        norm_lng = (dlng / dist) * min(step_size, dist)

        return current_lat + norm_lat, current_lng + norm_lng

    def process_shipment_tick(self, db: Session, shipment: Shipment) -> Dict[str, Any]:
        """
        Executes one full telemetry, ML, trust, and DPCB step for a single shipment.
        """
        now = datetime.utcnow()
        prod: Product = shipment.product

        # Advance GPS location towards Mysuru
        new_lat, new_lng = self.advance_waypoint(shipment.current_lat, shipment.current_lng)
        shipment.current_lat = round(new_lat, 4)
        shipment.current_lng = round(new_lng, 4)

        # Retrieve recent 10 readings
        recent_records = (
            db.query(SensorReading)
            .filter(SensorReading.shipment_id == shipment.id)
            .order_by(SensorReading.timestamp.desc())
            .limit(10)
            .all()
        )
        recent_records.reverse()

        last_reading = recent_records[-1] if recent_records else None
        prev_temp = last_reading.temperature if last_reading else prod.optimal_temp
        prev_hum = last_reading.humidity if last_reading else prod.min_humidity

        # Scenario behavior check
        active_fault = self.fault_injections.get(shipment.tracking_code)

        # Built-in demo behavior for Shipment 1 (CG-BLR-MYS-001 Fresh Strawberries)
        is_demo_strawberry = (shipment.tracking_code == "CG-BLR-MYS-001")

        if active_fault == "TEMP_CREEP" or (is_demo_strawberry and shipment.reefer_status in ["DEGRADED", "CRITICAL"]):
            # Progressive reefer degradation
            temp_step = random.uniform(0.15, 0.35)
            new_temp = min(11.5, prev_temp + temp_step)
            new_hum = max(78.0, prev_hum - random.uniform(0.1, 0.4))
            compressor_load = min(100.0, 85.0 + self.tick_counter * 2.0)
            door_open = 0
            shipment.reefer_status = "CRITICAL" if new_temp > 5.5 else "DEGRADED"

        elif active_fault == "DOOR_OPEN":
            # Rapid door opening air exchange
            new_temp = prev_temp + random.uniform(1.2, 2.0)
            new_hum = min(98.0, prev_hum + random.uniform(2.0, 4.0))
            compressor_load = 100.0
            door_open = 1
            shipment.reefer_status = "DEGRADED"

        elif active_fault == "SENSOR_FREEZE":
            # Exact frozen sensor value
            new_temp = prev_temp
            new_hum = prev_hum
            compressor_load = 65.0
            door_open = 0

        elif active_fault == "SPIKE":
            # Impossible electrical sensor jump
            new_temp = prev_temp + 8.5
            new_hum = prev_hum
            compressor_load = 65.0
            door_open = 0

        else:
            # Nominal safe thermal cycling
            hysteresis = 0.12 * (1 if self.tick_counter % 4 < 2 else -1)
            new_temp = round(prod.optimal_temp + hysteresis + random.uniform(-0.08, 0.08), 2)
            new_hum = round(prod.min_humidity + random.uniform(-0.5, 0.5), 1)
            compressor_load = random.uniform(55.0, 70.0)
            door_open = 0
            shipment.reefer_status = "NORMAL"

        # Record sensor reading
        sensor_read = SensorReading(
            shipment_id=shipment.id,
            sensor_id=f"SEN-{shipment.vehicle_id[-4:]}",
            timestamp=now,
            temperature=round(new_temp, 2),
            humidity=round(new_hum, 1),
            lat=shipment.current_lat,
            lng=shipment.current_lng,
            is_simulated=True
        )
        db.add(sensor_read)
        db.flush()

        # Compute rate of change from history
        delta_temp = new_temp - prev_temp
        temp_roc = delta_temp / 1.0 # 1 min nominal tick
        hum_roc = (new_hum - prev_hum) / 1.0

        # 1. Sensor Trust Assessment
        recent_dicts = [{"temperature": r.temperature, "humidity": r.humidity, "timestamp": r.timestamp} for r in recent_records]
        current_dict = {
            "temperature": new_temp,
            "humidity": new_hum,
            "timestamp": now,
            "door_open_events_last_hour": door_open
        }
        trust_eval = SensorTrustEngine.evaluate_sensor_trust(current_dict, recent_dicts)

        # 2. ML Inference (XGBoost + SHAP)
        predictor = get_predictor()
        ml_payload = {
            "current_temp": new_temp,
            "current_humidity": new_hum,
            "temp_rate_of_change": temp_roc,
            "humidity_rate_of_change": hum_roc,
            "compressor_load_pct": compressor_load,
            "door_open_events_last_hour": door_open,
            "sensor_jitter": 0.04 if not active_fault else 0.4,
            "product_min_temp": prod.min_temp,
            "product_max_temp": prod.max_temp,
            "transit_duration_hours": 1.5 + (self.tick_counter * 0.1)
        }
        ml_res = predictor.predict(ml_payload)

        # Persist ML Prediction
        prediction_rec = Prediction(
            shipment_id=shipment.id,
            timestamp=now,
            excursion_probability=ml_res["excursion_probability"],
            predicted_temp_30m=ml_res["predicted_temp_30m"],
            minutes_to_threshold=ml_res["minutes_to_threshold"],
            risk_level=ml_res["risk_level"],
            confidence_level=ml_res["confidence_level"],
            uncertainty_reason=trust_eval["reasons"][0] if trust_eval["data_quality_status"] != "TRUSTED" else ml_res["uncertainty_reason"],
            shap_factors_json=json.dumps(ml_res["shap_factors"])
        )
        db.add(prediction_rec)

        # 3. Dynamic Product Condition Budget (DPCB) Arrhenius Evaluation
        all_readings = recent_dicts + [current_dict]
        dpcb_eval = DPCBEngine.evaluate_condition_budget(
            all_readings,
            optimal_temp=prod.optimal_temp,
            max_safe_temp=prod.max_temp,
            nominal_shelf_life_hours=prod.shelf_life_hours,
            q10_factor=prod.q10_factor,
            min_safe_temp=prod.min_temp,
            product_name=prod.name,
            projected_slope_c_per_min=temp_roc,
        )

        cond_history = ProductConditionHistory(
            shipment_id=shipment.id,
            timestamp=now,
            condition_score=dpcb_eval["condition_score"],
            cumulative_degree_hours=dpcb_eval["cumulative_degree_hours"],
            remaining_shelf_life_hours=dpcb_eval["remaining_shelf_life_hours"],
            risk_category=dpcb_eval["risk_category"]
        )
        db.add(cond_history)

        # 4. Automated Alert & Predictive Rescue Generation
        alert_created = None
        if ml_res["risk_level"] in ["HIGH", "CRITICAL"] or new_temp > prod.max_temp or trust_eval["data_quality_status"] == "UNRELIABLE":
            # Check if active unacknowledged alert exists
            existing_alert = (
                db.query(Alert)
                .filter(Alert.shipment_id == shipment.id, Alert.is_acknowledged == False)
                .first()
            )
            if not existing_alert:
                alert_type = "TEMP_SPIKE" if new_temp > prod.max_temp else ("SENSOR_FAULT" if trust_eval["data_quality_status"] == "UNRELIABLE" else "REEFER_FAILURE")
                sev = "CRITICAL" if ml_res["risk_level"] == "CRITICAL" else "WARNING"
                msg = (
                    f"Thermal alert on {shipment.tracking_code}: Temp={new_temp:.1f}°C (Max={prod.max_temp}°C). "
                    f"Predicted 30m ahead: {ml_res['predicted_temp_30m']:.1f}°C ({ml_res['excursion_probability']*100:.0f}% risk). "
                    f"Sensor Status: {trust_eval['data_quality_status']}."
                )
                alert_obj = Alert(
                    shipment_id=shipment.id,
                    timestamp=now,
                    alert_type=alert_type,
                    severity=sev,
                    message=msg,
                    is_acknowledged=False
                )
                db.add(alert_obj)
                alert_created = msg

            # Generate / update dual-mode rescue recommendation with OSRM + Arrhenius
            facilities = db.query(ColdStorageFacility).all()
            all_shipments = db.query(Shipment).all()
            rescue_plan = RescueEngine.evaluate_rescue_options(
                shipment=shipment,
                facilities=facilities,
                excursion_probability=ml_res["excursion_probability"],
                predicted_temp_30m=ml_res["predicted_temp_30m"],
                minutes_to_threshold=ml_res["minutes_to_threshold"],
                remaining_thermal_budget_mins=dpcb_eval["remaining_safe_thermal_budget_mins"],
                remaining_potency_pct=dpcb_eval["remaining_potency_pct"],
                current_temp=new_temp,
                shap_factors=ml_res["shap_factors"],
                peer_shipments=all_shipments,
            )

            # Check if proposed intervention exists
            existing_rec = (
                db.query(InterventionRecommendation)
                .filter(InterventionRecommendation.shipment_id == shipment.id, InterventionRecommendation.status == "PROPOSED")
                .first()
            )
            top_fac = rescue_plan["nearest_facilities"][0] if rescue_plan["nearest_facilities"] else None
            fac_id = top_fac["facility_id"] if top_fac else None
            dist_km = top_fac["distance_km"] if top_fac else None
            time_mins = top_fac["estimated_travel_minutes"] if top_fac else None

            if existing_rec:
                existing_rec.timestamp = now
                existing_rec.action_type = rescue_plan["recommended_action"]
                existing_rec.priority = rescue_plan["recommended_priority"]
                existing_rec.rationale = rescue_plan["rationale"]
                existing_rec.facility_id = fac_id
                existing_rec.distance_km = dist_km
                existing_rec.estimated_time_minutes = time_mins
            else:
                interv = InterventionRecommendation(
                    shipment_id=shipment.id,
                    facility_id=fac_id,
                    timestamp=now,
                    action_type=rescue_plan["recommended_action"],
                    priority=rescue_plan["recommended_priority"],
                    rationale=rescue_plan["rationale"],
                    estimated_time_minutes=time_mins,
                    distance_km=dist_km,
                    status="PROPOSED"
                )
                db.add(interv)

        db.commit()

        return {
            "shipment_id": shipment.id,
            "tracking_code": shipment.tracking_code,
            "temperature": new_temp,
            "humidity": new_hum,
            "current_lat": shipment.current_lat,
            "current_lng": shipment.current_lng,
            "excursion_probability": ml_res["excursion_probability"],
            "predicted_temp_30m": ml_res["predicted_temp_30m"],
            "risk_level": ml_res["risk_level"],
            "sensor_trust_score": trust_eval["sensor_health_score"],
            "sensor_trust_status": trust_eval["data_quality_status"],
            "condition_score": dpcb_eval["condition_score"],
            "remaining_shelf_life_hours": dpcb_eval["remaining_shelf_life_hours"],
            "alert_created": alert_created
        }

    def run_tick(self) -> List[Dict[str, Any]]:
        """
        Runs one step across all active IN_TRANSIT shipments.
        """
        self.tick_counter += 1
        db = SessionLocal()
        results = []
        try:
            active_shipments = db.query(Shipment).filter(Shipment.status == "IN_TRANSIT").all()
            for s in active_shipments:
                res = self.process_shipment_tick(db, s)
                results.append(res)
            return results
        finally:
            db.close()

    async def _simulation_loop(self, interval_seconds: int = 15):
        while self.is_running:
            try:
                self.run_tick()
            except Exception as e:
                print(f"Simulator error in loop: {e}")
            await asyncio.sleep(interval_seconds)

    def start(self, interval_seconds: int = 15):
        if not self.is_running:
            self.is_running = True
            loop = asyncio.get_event_loop()
            self._task = loop.create_task(self._simulation_loop(interval_seconds))

    def stop(self):
        self.is_running = False
        if self._task and not self._task.done():
            self._task.cancel()

# Singleton instance
simulator_engine = CorridorSimulator()
