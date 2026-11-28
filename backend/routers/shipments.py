import io
import csv
import json
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import (
    Shipment, Product, SensorReading, Prediction, ProductConditionHistory,
    Alert, Incident, InterventionRecommendation, User
)
from backend.schemas import (
    ShipmentResponse, ShipmentDetailResponse, ShipmentCreate
)
from backend.auth import get_current_user

router = APIRouter(prefix="/api/shipments", tags=["Shipments"])

@router.get("", response_model=List[ShipmentResponse])
def list_shipments(
    status_filter: Optional[str] = Query(None, alias="status"),
    product_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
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
    current_user: User = Depends(get_current_user)
):
    prod = db.query(Product).filter(Product.id == shipment_in.product_id).first()
    if not prod:
        raise HTTPException(status_code=400, detail="Invalid product_id")

    existing = db.query(Shipment).filter(Shipment.tracking_code == shipment_in.tracking_code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Shipment tracking code already exists")

    new_shipment = Shipment(
        tracking_code=shipment_in.tracking_code,
        product_id=shipment_in.product_id,
        origin_name=shipment_in.origin_name,
        origin_lat=shipment_in.origin_lat,
        origin_lng=shipment_in.origin_lng,
        dest_name=shipment_in.dest_name,
        dest_lat=shipment_in.dest_lat,
        dest_lng=shipment_in.dest_lng,
        current_lat=shipment_in.current_lat,
        current_lng=shipment_in.current_lng,
        departure_time=shipment_in.departure_time,
        eta=shipment_in.eta,
        status=shipment_in.status,
        initial_quality_score=shipment_in.initial_quality_score,
        vehicle_id=shipment_in.vehicle_id,
        reefer_status=shipment_in.reefer_status
    )
    db.add(new_shipment)
    db.commit()
    db.refresh(new_shipment)
    return new_shipment

@router.get("/{shipment_id}", response_model=ShipmentDetailResponse)
def get_shipment_detail(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return shipment

@router.get("/{shipment_id}/report")
def export_shipment_report(
    shipment_id: int,
    format: str = Query("json", regex="^(json|csv)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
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
            headers={"Content-Disposition": f"attachment; filename=shipment_{shipment.tracking_code}_telemetry.csv"}
        )

    # JSON report
    report_data = {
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
            "coordinates": {"lat": shipment.current_lat, "lng": shipment.current_lng}
        },
        "telemetry_count": len(readings),
        "latest_condition": {
            "condition_score": conditions[-1].condition_score if conditions else 100.0,
            "remaining_shelf_life_hours": conditions[-1].remaining_shelf_life_hours if conditions else shipment.product.shelf_life_hours,
            "cumulative_degree_hours": conditions[-1].cumulative_degree_hours if conditions else 0.0,
            "risk_category": conditions[-1].risk_category if conditions else "OPTIMAL"
        },
        "latest_prediction": {
            "excursion_probability": predictions[-1].excursion_probability if predictions else 0.0,
            "predicted_temp_30m": predictions[-1].predicted_temp_30m if predictions else shipment.product.optimal_temp,
            "risk_level": predictions[-1].risk_level if predictions else "LOW",
            "confidence_level": predictions[-1].confidence_level if predictions else 1.0,
            "shap_factors": json.loads(predictions[-1].shap_factors_json) if (predictions and predictions[-1].shap_factors_json) else {}
        },
        "alerts": [{"timestamp": a.timestamp.isoformat(), "type": a.alert_type, "severity": a.severity, "message": a.message} for a in alerts],
        "interventions": [{"action": i.action_type, "priority": i.priority, "status": i.status, "rationale": i.rationale} for i in interventions]
    }
    return report_data
