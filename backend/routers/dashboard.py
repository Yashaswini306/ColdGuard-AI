from datetime import datetime
from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.auth import get_current_user
from backend.database import get_db
from backend.models import (
    Alert,
    ColdStorageFacility,
    Prediction,
    Product,
    ProductConditionHistory,
    SensorReading,
    Shipment,
    User,
)
from backend.routing import get_nh275_corridor_route, get_road_route
from backend.services.dpcb_engine import DPCBEngine
from backend.services.sensor_trust import SensorTrustEngine

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard & Analytics"])


@router.get("/kpis")
def get_dashboard_kpis(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    active_shipments = (
        db.query(Shipment)
        .filter(Shipment.status.in_(["IN_TRANSIT", "REROUTED"]))
        .order_by(Shipment.id.asc())
        .all()
    )
    total_active = len(active_shipments)

    critical_count = 0
    high_count = 0
    safe_count = 0
    trust_scores = []
    shipment_summaries = []
    diversion_routes = []

    facilities = db.query(ColdStorageFacility).all()

    for s in active_shipments:
        latest_pred = (
            db.query(Prediction)
            .filter(Prediction.shipment_id == s.id)
            .order_by(Prediction.timestamp.desc())
            .first()
        )
        recent_readings = (
            db.query(SensorReading)
            .filter(SensorReading.shipment_id == s.id)
            .order_by(SensorReading.timestamp.asc())
            .all()
        )
        latest_reading = recent_readings[-1] if recent_readings else None

        risk = latest_pred.risk_level if latest_pred else "LOW"
        if risk == "CRITICAL":
            critical_count += 1
        elif risk == "HIGH":
            high_count += 1
        else:
            safe_count += 1

        prod = s.product
        cur_temp = latest_reading.temperature if latest_reading else (prod.optimal_temp if prod else 2.0)
        cur_hum = latest_reading.humidity if latest_reading else (prod.min_humidity if prod else 70.0)

        readings_dicts = [
            {"temperature": r.temperature, "humidity": r.humidity, "timestamp": r.timestamp}
            for r in recent_readings
        ]
        kinetics = DPCBEngine.evaluate_condition_budget(
            readings=readings_dicts,
            optimal_temp=prod.optimal_temp if prod else 2.0,
            max_safe_temp=prod.max_temp if prod else 4.0,
            nominal_shelf_life_hours=prod.shelf_life_hours if prod else 240.0,
            q10_factor=prod.q10_factor if prod else 2.2,
            min_safe_temp=prod.min_temp if prod else 0.0,
            product_name=prod.name if prod else "Fresh Dairy",
        )

        # Evaluate real Sensor Trust
        if len(readings_dicts) >= 2:
            trust_eval = SensorTrustEngine.evaluate_sensor_trust(readings_dicts[-1], readings_dicts[:-1])
            trust_score = trust_eval["sensor_health_score"]
            trust_status = trust_eval["data_quality_status"]
        else:
            trust_score = 96.5
            trust_status = "TRUSTED"
        trust_scores.append(trust_score)

        # Real OSRM polyline from truck to destination (or nearest hub if at-risk)
        if risk in ("HIGH", "CRITICAL") and facilities:
            nearest_fac = min(
                facilities,
                key=lambda f: get_road_route(s.current_lat, s.current_lng, f.lat, f.lng)["duration_minutes"],
            )
            divert_route = get_road_route(s.current_lat, s.current_lng, nearest_fac.lat, nearest_fac.lng)
            diversion_routes.append(
                {
                    "shipment_id": s.id,
                    "tracking_code": s.tracking_code,
                    "target_name": nearest_fac.name,
                    "distance_km": divert_route["distance_km"],
                    "duration_minutes": divert_route["duration_minutes"],
                    "coordinates": divert_route["coordinates"],
                    "source": divert_route["source"],
                }
            )

        shipment_summaries.append(
            {
                "id": s.id,
                "tracking_code": s.tracking_code,
                "product_name": prod.name if prod else "Unknown",
                "vehicle_id": s.vehicle_id,
                "status": s.status,
                "reefer_status": s.reefer_status,
                "current_temp": round(cur_temp, 2),
                "current_humidity": round(cur_hum, 1),
                "product_min_temp": prod.min_temp if prod else 0.0,
                "product_max_temp": prod.max_temp if prod else 4.0,
                "predicted_temp_30m": latest_pred.predicted_temp_30m if latest_pred else round(cur_temp, 2),
                "excursion_probability": latest_pred.excursion_probability if latest_pred else 0.0,
                "risk_level": risk,
                "condition_score": kinetics["remaining_potency_pct"],
                "remaining_shelf_life_hours": kinetics["remaining_shelf_life_hours"],
                "remaining_safe_thermal_budget_mins": kinetics["remaining_safe_thermal_budget_mins"],
                "arrhenius_acceleration_x": kinetics["arrhenius_acceleration_x"],
                "sensor_health_score": trust_score,
                "data_quality_status": trust_status,
                "current_lat": s.current_lat,
                "current_lng": s.current_lng,
            }
        )

    avg_trust = round(sum(trust_scores) / max(1, len(trust_scores)), 1)
    unack_alerts = db.query(Alert).filter(Alert.is_acknowledged == False).count()
    compliance_rate = round((safe_count / max(1, total_active)) * 100.0, 1) if total_active > 0 else 100.0
    corridor_route = get_nh275_corridor_route()

    return {
        "timestamp": datetime.utcnow().isoformat(),
        "total_active_shipments": total_active,
        "critical_risk_count": critical_count,
        "high_risk_count": high_count,
        "safe_nominal_count": safe_count,
        "average_sensor_trust_score": avg_trust,
        "unacknowledged_alerts_count": unack_alerts,
        "coldchain_compliance_rate_pct": compliance_rate,
        "estimated_cargo_equity_protected_usd": round(total_active * 6500.0 * (compliance_rate / 100.0), 2),
        "corridor_overview": {
            "name": "Bengaluru-Mysuru Expressway (NH-275)",
            "total_facilities": len(facilities),
            "ambient_temp_celsius": 31.2,
            "expressway_traffic_flow": "MODERATE",
            "osrm_corridor_distance_km": corridor_route["distance_km"],
            "osrm_corridor_duration_mins": corridor_route["duration_minutes"],
            "osrm_routing_source": corridor_route["source"],
            "corridor_polyline": corridor_route["coordinates"],
        },
        "diversion_routes": diversion_routes,
        "active_shipments": shipment_summaries,
    }


@router.get("/dpcb-comparison")
def get_dpcb_isothermal_demonstration(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    strawberry = db.query(Product).filter(Product.name == "Fresh Strawberries").first()
    spec = {
        "name": strawberry.name if strawberry else "Fresh Strawberries",
        "optimal_temp": strawberry.optimal_temp if strawberry else 1.0,
        "min_temp": strawberry.min_temp if strawberry else 0.0,
        "max_temp": strawberry.max_temp if strawberry else 4.0,
        "shelf_life_hours": strawberry.shelf_life_hours if strawberry else 168.0,
        "q10_factor": strawberry.q10_factor if strawberry else 2.2,
    }

    now = datetime.utcnow()
    readings_a = [
        {"temperature": 1.2, "timestamp": now.replace(minute=0, second=0)},
        {"temperature": 1.4, "timestamp": now.replace(minute=15, second=0)},
        {"temperature": 1.8, "timestamp": now.replace(minute=30, second=0)},
        {"temperature": 5.0, "timestamp": now.replace(minute=45, second=0)},
    ]
    readings_b = [
        {"temperature": 7.8, "timestamp": now.replace(minute=0, second=0)},
        {"temperature": 8.9, "timestamp": now.replace(minute=15, second=0)},
        {"temperature": 6.8, "timestamp": now.replace(minute=30, second=0)},
        {"temperature": 5.0, "timestamp": now.replace(minute=45, second=0)},
    ]

    return DPCBEngine.compare_isothermal_exposure(
        shipment_a_readings=readings_a,
        shipment_b_readings=readings_b,
        current_temp=5.0,
        product_spec=spec,
    )
