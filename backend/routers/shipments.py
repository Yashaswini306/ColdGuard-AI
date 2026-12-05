from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session
from typing import List, Optional
import csv
import io
import json
import hashlib
from datetime import datetime

from backend.auth import get_current_user
from backend.database import get_db
from backend.models import (
    Alert,
    Incident,
    InterventionRecommendation,
    Prediction,
    Product,
    ProductConditionHistory,
    SensorReading,
    Shipment,
    User,
)
from backend.schemas import ShipmentCreate, ShipmentDetailResponse, ShipmentResponse
from backend.services.dpcb_engine import DPCBEngine
from backend.services.sensor_trust import SensorTrustEngine
from ml.kinetics import resolve_cargo_profile

router = APIRouter(prefix="/api/shipments", tags=["Shipments"])


@router.get("", response_model=List[ShipmentResponse])
def list_shipments(
    status_filter: Optional[str] = Query(None, alias="status"),
    product_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Shipment)
    if status_filter:
        query = query.filter(Shipment.status == status_filter)
    if product_id:
        query = query.filter(Shipment.product_id == product_id)
    return query.order_by(Shipment.id.asc()).all()


@router.post("", response_model=ShipmentResponse, status_code=status.HTTP_201_CREATED)
def create_shipment(
    shipment_in: ShipmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prod = db.query(Product).filter(Product.id == shipment_in.product_id).first()
    if not prod:
        raise HTTPException(status_code=400, detail="Invalid product_id")

    existing = db.query(Shipment).filter(Shipment.tracking_code == shipment_in.tracking_code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Shipment tracking code already exists")

    new_shipment = Shipment(**shipment_in.dict())
    db.add(new_shipment)
    db.commit()
    db.refresh(new_shipment)
    return new_shipment


@router.get("/{shipment_id}", response_model=ShipmentDetailResponse)
def get_shipment_detail(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return shipment


@router.get("/{shipment_id}/digital-twin")
def get_shipment_digital_twin(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns full Digital Twin Physics Workstation data:
    - Multi-zone compartment telemetry (Chilled Zone vs Frozen Zone)
    - Isolation Forest Sensor Trust evaluation
    - Deterministic Arrhenius Potency Decay Curve & Safe Thermal Budget
    - Verifiable SHA-256 Compliance Certificate Metadata
    """
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    prod = shipment.product
    prof = resolve_cargo_profile(prod.name if prod else "Fresh Dairy")
    readings = (
        db.query(SensorReading)
        .filter(SensorReading.shipment_id == shipment.id)
        .order_by(SensorReading.timestamp.asc())
        .all()
    )
    preds = (
        db.query(Prediction)
        .filter(Prediction.shipment_id == shipment.id)
        .order_by(Prediction.timestamp.desc())
        .all()
    )

    readings_dicts = [
        {"temperature": r.temperature, "humidity": r.humidity, "timestamp": r.timestamp}
        for r in readings
    ]
    latest_temp = readings[-1].temperature if readings else prof["optimal_temp"]
    latest_hum = readings[-1].humidity if readings else 78.0

    # Calculate slope from last 2 readings
    slope = 0.0
    if len(readings) >= 2:
        dt_mins = max(1.0, abs((readings[-1].timestamp - readings[-2].timestamp).total_seconds()) / 60.0)
        slope = (readings[-1].temperature - readings[-2].temperature) / dt_mins

    kinetics = DPCBEngine.evaluate_condition_budget(
        readings=readings_dicts,
        optimal_temp=prod.optimal_temp if prod else prof["optimal_temp"],
        max_safe_temp=prod.max_temp if prod else prof["max_temp"],
        nominal_shelf_life_hours=prod.shelf_life_hours if prod else prof["nominal_shelf_life_hours"],
        q10_factor=prod.q10_factor if prod else prof["q10_factor"],
        min_safe_temp=prod.min_temp if prod else prof["min_temp"],
        product_name=prod.name if prod else prof["key"],
        projected_slope_c_per_min=slope,
    )

    if len(readings_dicts) >= 2:
        trust = SensorTrustEngine.evaluate_sensor_trust(readings_dicts[-1], readings_dicts[:-1])
    else:
        trust = SensorTrustEngine.evaluate_sensor_trust(
            {"temperature": latest_temp, "humidity": latest_hum, "timestamp": datetime.utcnow()}, []
        )

    # Multi-zone telemetry (Chilled Zone 1 & Frozen/Evaporator Zone 2)
    is_ultracold = prof["optimal_temp"] < -5.0
    chilled_zone_temp = round(latest_temp, 2) if not is_ultracold else round(2.8 + (latest_temp - prof["optimal_temp"]) * 0.25, 2)
    frozen_zone_temp = round(latest_temp, 2) if is_ultracold else round(-18.4 + max(0.0, latest_temp - prof["max_temp"]) * 1.15, 2)

    batch_id = f"CG-BATCH-{shipment.tracking_code}-{shipment.id:03d}"
    cert_payload = (
        f"{batch_id}|{shipment.tracking_code}|{prod.name if prod else 'Cargo'}|"
        f"{kinetics['remaining_potency_pct']}|{kinetics['cumulative_degree_hours']}|{len(readings)}"
    )
    sha256_hash = hashlib.sha256(cert_payload.encode()).hexdigest()

    latest_pred = preds[0] if preds else None
    shap_factors = {}
    if latest_pred and latest_pred.shap_factors_json:
        try:
            shap_factors = json.loads(latest_pred.shap_factors_json)
        except Exception:
            shap_factors = {}

    return {
        "shipment": {
            "id": shipment.id,
            "tracking_code": shipment.tracking_code,
            "vehicle_id": shipment.vehicle_id,
            "status": shipment.status,
            "reefer_status": shipment.reefer_status,
            "origin_name": shipment.origin_name,
            "dest_name": shipment.dest_name,
            "departure_time": shipment.departure_time.isoformat(),
            "eta": shipment.eta.isoformat(),
            "current_lat": shipment.current_lat,
            "current_lng": shipment.current_lng,
            "product_name": prod.name if prod else "Cargo",
            "min_temp": prod.min_temp if prod else prof["min_temp"],
            "max_temp": prod.max_temp if prod else prof["max_temp"],
            "optimal_temp": prod.optimal_temp if prod else prof["optimal_temp"],
        },
        "zones": {
            "chilled_zone": {
                "name": "Zone A — Main Chilled Compartment",
                "temp_c": chilled_zone_temp,
                "humidity_pct": round(latest_hum, 1),
                "target_range": "0.0°C to 8.0°C",
                "status": "BREACH" if chilled_zone_temp > 8.0 else ("WARNING" if chilled_zone_temp > 4.5 else "NOMINAL"),
            },
            "frozen_zone": {
                "name": "Zone B — Ultra-Cold / PCM Evaporator Core",
                "temp_c": frozen_zone_temp,
                "humidity_pct": round(max(45.0, latest_hum - 18.0), 1),
                "target_range": "-25.0°C to -15.0°C",
                "status": "BREACH" if frozen_zone_temp > -14.0 else "NOMINAL",
            },
        },
        "sensor_trust": trust,
        "arrhenius_kinetics": kinetics,
        "telemetry_history": [
            {
                "timestamp": r.timestamp.isoformat(),
                "time_label": r.timestamp.strftime("%H:%M"),
                "temperature": r.temperature,
                "humidity": r.humidity,
            }
            for r in readings[-30:]
        ],
        "latest_prediction": {
            "excursion_probability": latest_pred.excursion_probability if latest_pred else 0.05,
            "predicted_temp_30m": latest_pred.predicted_temp_30m if latest_pred else latest_temp,
            "risk_level": latest_pred.risk_level if latest_pred else "LOW",
            "shap_factors": shap_factors,
        },
        "compliance_certificate": {
            "batch_id": batch_id,
            "sha256_hash": sha256_hash,
            "issued_at": datetime.utcnow().isoformat(),
            "verdict": "COMPLIANT_RELEASE" if kinetics["remaining_potency_pct"] >= prof["critical_potency_floor_pct"] else "QUARANTINED_HOLD",
            "cargo_profile": prof["label"],
            "qr_verification_uri": f"https://coldguard.ai/verify/{sha256_hash[:16]}",
        },
    }


@router.get("/{shipment_id}/report")
def export_shipment_report(
    shipment_id: int,
    format: str = Query("json", pattern="^(json|csv)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    readings = db.query(SensorReading).filter(SensorReading.shipment_id == shipment_id).order_by(SensorReading.timestamp.asc()).all()
    predictions = db.query(Prediction).filter(Prediction.shipment_id == shipment_id).order_by(Prediction.timestamp.asc()).all()
    conditions = db.query(ProductConditionHistory).filter(ProductConditionHistory.shipment_id == shipment_id).order_by(ProductConditionHistory.timestamp.asc()).all()
    alerts = db.query(Alert).filter(Alert.shipment_id == shipment_id).order_by(Alert.timestamp.asc()).all()
    interventions = db.query(InterventionRecommendation).filter(InterventionRecommendation.shipment_id == shipment_id).all()

    if format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Timestamp", "Sensor_ID", "Temperature_C", "Humidity_Pct", "Lat", "Lng"])
        for r in readings:
            writer.writerow([r.timestamp.isoformat(), r.sensor_id, r.temperature, r.humidity, r.lat, r.lng])
        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=shipment_{shipment.tracking_code}_telemetry.csv"},
        )

    return {
        "shipment": {
            "id": shipment.id,
            "tracking_code": shipment.tracking_code,
            "product": shipment.product.name,
            "origin": shipment.origin_name,
            "destination": shipment.dest_name,
            "status": shipment.status,
            "reefer_status": shipment.reefer_status,
            "vehicle_id": shipment.vehicle_id,
            "departure_time": shipment.departure_time.isoformat(),
            "eta": shipment.eta.isoformat(),
            "coordinates": {"lat": shipment.current_lat, "lng": shipment.current_lng},
        },
        "telemetry_count": len(readings),
        "latest_condition": {
            "condition_score": conditions[-1].condition_score if conditions else 100.0,
            "remaining_shelf_life_hours": conditions[-1].remaining_shelf_life_hours if conditions else shipment.product.shelf_life_hours,
            "cumulative_degree_hours": conditions[-1].cumulative_degree_hours if conditions else 0.0,
            "risk_category": conditions[-1].risk_category if conditions else "OPTIMAL",
        },
        "latest_prediction": {
            "excursion_probability": predictions[-1].excursion_probability if predictions else 0.0,
            "predicted_temp_30m": predictions[-1].predicted_temp_30m if predictions else shipment.product.optimal_temp,
            "risk_level": predictions[-1].risk_level if predictions else "LOW",
            "confidence_level": predictions[-1].confidence_level if predictions else 1.0,
            "shap_factors": json.loads(predictions[-1].shap_factors_json) if (predictions and predictions[-1].shap_factors_json) else {},
        },
        "alerts": [{"timestamp": a.timestamp.isoformat(), "type": a.alert_type, "severity": a.severity, "message": a.message} for a in alerts],
        "interventions": [{"action": i.action_type, "priority": i.priority, "status": i.status, "rationale": i.rationale} for i in interventions],
    }
