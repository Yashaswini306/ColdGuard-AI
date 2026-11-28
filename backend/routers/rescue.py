from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from backend.database import get_db
from backend.models import (
    Shipment, ColdStorageFacility, Prediction, InterventionRecommendation,
    Incident, User
)
from backend.schemas import InterventionRecommendationResponse
from backend.services.rescue_engine import RescueEngine
from backend.auth import get_current_user

router = APIRouter(prefix="/api/rescue", tags=["Predictive Rescue Intelligence"])

@router.get("/recommendations", response_model=List[InterventionRecommendationResponse])
def list_rescue_recommendations(
    status_filter: Optional[str] = "PROPOSED",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(InterventionRecommendation)
    if status_filter:
        query = query.filter(InterventionRecommendation.status == status_filter)
    return query.order_by(InterventionRecommendation.timestamp.desc()).all()

@router.get("/{shipment_id}/options")
def get_rescue_options_for_shipment(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    pred = (
        db.query(Prediction)
        .filter(Prediction.shipment_id == shipment_id)
        .order_by(Prediction.timestamp.desc())
        .first()
    )
    proba = pred.excursion_probability if pred else 0.5
    pred_temp = pred.predicted_temp_30m if pred else shipment.product.optimal_temp
    mins_thresh = pred.minutes_to_threshold if pred else 30.0

    facilities = db.query(ColdStorageFacility).all()
    plan = RescueEngine.evaluate_rescue_options(
        shipment=shipment,
        facilities=facilities,
        excursion_probability=proba,
        predicted_temp_30m=pred_temp,
        minutes_to_threshold=mins_thresh
    )
    return plan

@router.post("/{recommendation_id}/approve")
def approve_rescue_recommendation(
    recommendation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    rec = db.query(InterventionRecommendation).filter(InterventionRecommendation.id == recommendation_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Rescue recommendation not found")

    if rec.status == "ACCEPTED":
        return {"message": "Recommendation is already approved and in execution", "status": "ACCEPTED"}

    shipment = db.query(Shipment).filter(Shipment.id == rec.shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    # Execute human approval logic:
    rec.status = "ACCEPTED"
    shipment.status = "REROUTED"

    # If diverting to a facility, update facility reservation
    target_facility = None
    if rec.facility_id:
        target_facility = db.query(ColdStorageFacility).filter(ColdStorageFacility.id == rec.facility_id).first()
        if target_facility and target_facility.available_capacity_tons >= 2.0:
            target_facility.available_capacity_tons = round(target_facility.available_capacity_tons - 2.0, 1)

    # Log Incident / Mitigation Action
    incident = Incident(
        shipment_id=shipment.id,
        timestamp=datetime.utcnow(),
        title=f"Rescue Plan Executed: {rec.action_type}",
        description=(
            f"Approved by {current_user.full_name} ({current_user.email}). "
            f"Shipment {shipment.tracking_code} rerouted towards "
            f"{target_facility.name if target_facility else 'authorized corridor waypoint'}. "
            f"Rationale: {rec.rationale}"
        ),
        severity="HIGH",
        status="MITIGATING",
        action_taken=f"Driver and dispatch notified. Waypoint updated to {target_facility.city if target_facility else 'Corridor Halt'}."
    )
    db.add(incident)
    db.commit()

    return {
        "message": f"Rescue recommendation #{rec.id} successfully approved by {current_user.full_name}.",
        "recommendation_id": rec.id,
        "shipment_status": shipment.status,
        "assigned_facility": target_facility.name if target_facility else None,
        "new_facility_capacity_tons": target_facility.available_capacity_tons if target_facility else None,
        "incident_logged": incident.title
    }

@router.post("/{recommendation_id}/reject")
def reject_rescue_recommendation(
    recommendation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    rec = db.query(InterventionRecommendation).filter(InterventionRecommendation.id == recommendation_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Rescue recommendation not found")

    rec.status = "REJECTED"
    db.commit()
    return {"message": f"Recommendation #{rec.id} rejected.", "status": "REJECTED"}
