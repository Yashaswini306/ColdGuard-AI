from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Dict, Any, List
from datetime import datetime

from backend.database import get_db
from backend.models import (
    Shipment, SensorReading, Prediction, ProductConditionHistory,
    Alert, ColdStorageFacility, User, Product
)
from backend.services.dpcb_engine import DPCBEngine
from backend.services.sensor_trust import SensorTrustEngine
from backend.auth import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard & Analytics"])

@router.get("/kpis")
def get_dashboard_kpis(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    active_shipments = db.query(Shipment).filter(Shipment.status.in_(["IN_TRANSIT", "REROUTED"])).all()
    total_active = len(active_shipments)

    critical_count = 0
    high_count = 0
    safe_count = 0
    trust_scores = []

    shipment_summaries = []

    for s in active_shipments:
        latest_pred = (
            db.query(Prediction)
            .filter(Prediction.shipment_id == s.id)
            .order_by(Prediction.timestamp.desc())
            .first()
        )
        latest_reading = (
            db.query(SensorReading)
            .filter(SensorReading.shipment_id == s.id)
            .order_by(SensorReading.timestamp.desc())
            .first()
        )
        latest_cond = (
            db.query(ProductConditionHistory)
            .filter(ProductConditionHistory.shipment_id == s.id)
            .order_by(ProductConditionHistory.timestamp.desc())
            .first()
        )

        risk = latest_pred.risk_level if latest_pred else "LOW"
        if risk == "CRITICAL":
            critical_count += 1
        elif risk == "HIGH":
            high_count += 1
        else:
            safe_count += 1

        # Sensor trust
        cur_temp = latest_reading.temperature if latest_reading else s.product.optimal_temp
        cur_hum = latest_reading.humidity if latest_reading else s.product.min_humidity

        trust_score = 95.0
        if latest_pred and latest_pred.uncertainty_reason and "Sensor" in latest_pred.uncertainty_reason:
            trust_score = 65.0
        trust_scores.append(trust_score)

        shipment_summaries.append({
            "id": s.id,
            "tracking_code": s.tracking_code,
            "product_name": s.product.name,
            "vehicle_id": s.vehicle_id,
            "status": s.status,
            "reefer_status": s.reefer_status,
            "current_temp": cur_temp,
            "current_humidity": cur_hum,
            "product_min_temp": s.product.min_temp,
            "product_max_temp": s.product.max_temp,
            "predicted_temp_30m": latest_pred.predicted_temp_30m if latest_pred else cur_temp,
            "excursion_probability": latest_pred.excursion_probability if latest_pred else 0.0,
            "risk_level": risk,
            "condition_score": latest_cond.condition_score if latest_cond else 100.0,
            "remaining_shelf_life_hours": latest_cond.remaining_shelf_life_hours if latest_cond else s.product.shelf_life_hours,
            "current_lat": s.current_lat,
            "current_lng": s.current_lng
        })

    avg_trust = round(sum(trust_scores) / max(1, len(trust_scores)), 1)
    unack_alerts = db.query(Alert).filter(Alert.is_acknowledged == False).count()
    compliance_rate = round(((safe_count) / max(1, total_active)) * 100.0, 1) if total_active > 0 else 100.0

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
            "total_facilities": 6,
            "ambient_temp_celsius": 29.5,
            "expressway_traffic_flow": "OPTIMAL"
        },
        "active_shipments": shipment_summaries
    }

@router.get("/dpcb-comparison")
def get_dpcb_isothermal_demonstration(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Unique Feature 2 Demonstration:
    Compares two strawberry shipments currently at an identical instantaneous 5.0°C.
    Shipment A had ideal prior chilling; Shipment B had prior thermal creep.
    """
    strawberry = db.query(Product).filter(Product.name == "Fresh Strawberries").first()
    spec = {
        "optimal_temp": strawberry.optimal_temp if strawberry else 1.0,
        "max_temp": strawberry.max_temp if strawberry else 4.0,
        "shelf_life_hours": strawberry.shelf_life_hours if strawberry else 168.0,
        "q10_factor": strawberry.q10_factor if strawberry else 2.2
    }

    # Synthetic realistic readings for Shipment A (Safe controlled chilled journey, recent minor step to 5.0°C)
    now = datetime.utcnow()
    readings_a = [
        {"temperature": 1.2, "timestamp": now.replace(minute=0)},
        {"temperature": 1.4, "timestamp": now.replace(minute=15)},
        {"temperature": 1.8, "timestamp": now.replace(minute=30)},
        {"temperature": 5.0, "timestamp": now.replace(minute=45)}
    ]

    # Synthetic readings for Shipment B (Prolonged elevated heat exposure earlier, currently at 5.0°C)
    readings_b = [
        {"temperature": 6.8, "timestamp": now.replace(minute=0)},
        {"temperature": 7.5, "timestamp": now.replace(minute=15)},
        {"temperature": 6.2, "timestamp": now.replace(minute=30)},
        {"temperature": 5.0, "timestamp": now.replace(minute=45)}
    ]

    comparison = DPCBEngine.compare_isothermal_exposure(
        shipment_a_readings=readings_a,
        shipment_b_readings=readings_b,
        current_temp=5.0,
        product_spec=spec
    )
    return comparison
