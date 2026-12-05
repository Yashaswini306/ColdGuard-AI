import json
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.auth import get_current_user
from backend.database import get_db
from backend.models import (
    Alert,
    ColdStorageFacility,
    Incident,
    InterventionRecommendation,
    Prediction,
    ProductConditionHistory,
    SensorReading,
    Shipment,
    User,
)
from backend.schemas import InterventionRecommendationResponse
from backend.services.dpcb_engine import DPCBEngine
from backend.services.rescue_engine import RescueEngine

router = APIRouter(prefix="/api/rescue", tags=["Predictive Rescue Intelligence"])


class StrandedSimulationPayload(BaseModel):
    shipment_id: Optional[int] = None
    tracking_code: Optional[str] = None
    dead_zone_lat: float = 12.6420  # Channapatna-Maddur highway dead-zone midpoint
    dead_zone_lng: float = 77.1450
    cabin_temp_c: float = 9.4


def _build_shipment_rescue_plan(
    db: Session,
    shipment: Shipment,
    facilities: List[ColdStorageFacility],
    all_shipments: List[Shipment],
    force_stranded: bool = False,
) -> dict:
    pred = (
        db.query(Prediction)
        .filter(Prediction.shipment_id == shipment.id)
        .order_by(Prediction.timestamp.desc())
        .first()
    )
    readings = (
        db.query(SensorReading)
        .filter(SensorReading.shipment_id == shipment.id)
        .order_by(SensorReading.timestamp.asc())
        .all()
    )
    cond = (
        db.query(ProductConditionHistory)
        .filter(ProductConditionHistory.shipment_id == shipment.id)
        .order_by(ProductConditionHistory.timestamp.desc())
        .first()
    )

    prod = shipment.product
    readings_dicts = [
        {"temperature": r.temperature, "humidity": r.humidity, "timestamp": r.timestamp}
        for r in readings
    ]
    cur_temp = readings[-1].temperature if readings else (prod.optimal_temp if prod else 2.0)

    kinetics = DPCBEngine.evaluate_condition_budget(
        readings=readings_dicts,
        optimal_temp=prod.optimal_temp if prod else 2.0,
        max_safe_temp=prod.max_temp if prod else 4.0,
        nominal_shelf_life_hours=prod.shelf_life_hours if prod else 240.0,
        q10_factor=prod.q10_factor if prod else 2.2,
        min_safe_temp=prod.min_temp if prod else 0.0,
        product_name=prod.name if prod else "Fresh Dairy",
    )

    proba = pred.excursion_probability if pred else 0.5
    pred_temp = pred.predicted_temp_30m if pred else cur_temp
    mins_thresh = pred.minutes_to_threshold if pred else kinetics["remaining_safe_thermal_budget_mins"]

    shap_factors = {}
    if pred and pred.shap_factors_json:
        try:
            shap_factors = json.loads(pred.shap_factors_json)
        except Exception:
            shap_factors = {}

    # Force stranded budget tightening if simulator triggered dead-zone mode
    thermal_budget = kinetics["remaining_safe_thermal_budget_mins"]
    if force_stranded or (shipment.reefer_status == "FAILED"):
        thermal_budget = min(thermal_budget, 8.5)

    plan = RescueEngine.evaluate_rescue_options(
        shipment=shipment,
        facilities=facilities,
        excursion_probability=proba,
        predicted_temp_30m=pred_temp,
        minutes_to_threshold=mins_thresh,
        remaining_thermal_budget_mins=thermal_budget,
        remaining_potency_pct=cond.condition_score if cond else kinetics["remaining_potency_pct"],
        current_temp=cur_temp,
        shap_factors=shap_factors,
        peer_shipments=all_shipments,
        force_stranded_mode=force_stranded or (shipment.reefer_status == "FAILED"),
    )
    return plan


@router.get("/recommendations")
def list_rescue_recommendations(
    status_filter: Optional[str] = "PROPOSED",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns persisted intervention recommendations enriched with live Dual-Mode
    (Mode A Hub Diversion & Mode B Dead-Zone Stranded Survival) telemetry plans.
    """
    query = db.query(InterventionRecommendation)
    if status_filter and status_filter != "ALL":
        query = query.filter(InterventionRecommendation.status == status_filter)
    recs = query.order_by(InterventionRecommendation.timestamp.desc()).all()

    facilities = db.query(ColdStorageFacility).all()
    all_shipments = db.query(Shipment).all()

    enriched = []
    seen_shipments = set()
    for r in recs:
        seen_shipments.add(r.shipment_id)
        ship = db.query(Shipment).filter(Shipment.id == r.shipment_id).first()
        plan = _build_shipment_rescue_plan(db, ship, facilities, all_shipments) if ship else None
        enriched.append(
            {
                "id": r.id,
                "shipment_id": r.shipment_id,
                "facility_id": r.facility_id,
                "timestamp": r.timestamp.isoformat(),
                "action_type": r.action_type,
                "priority": r.priority,
                "rationale": r.rationale,
                "estimated_time_minutes": r.estimated_time_minutes,
                "distance_km": r.distance_km,
                "status": r.status,
                "live_plan": plan,
            }
        )

    # Also evaluate any at-risk / failed / degraded active shipments without an open recommendation
    for s in all_shipments:
        if s.id not in seen_shipments and s.reefer_status in ("DEGRADED", "CRITICAL", "FAILED"):
            plan = _build_shipment_rescue_plan(db, s, facilities, all_shipments)
            enriched.append(
                {
                    "id": None,
                    "shipment_id": s.id,
                    "facility_id": plan["nearest_facilities"][0]["facility_id"] if plan["nearest_facilities"] else None,
                    "timestamp": datetime.utcnow().isoformat(),
                    "action_type": plan["recommended_action"],
                    "priority": plan["recommended_priority"],
                    "rationale": plan["rationale"],
                    "estimated_time_minutes": plan["nearest_hub_road_eta_mins"],
                    "distance_km": plan["nearest_facilities"][0]["distance_km"] if plan["nearest_facilities"] else None,
                    "status": "PROPOSED",
                    "live_plan": plan,
                }
            )

    return enriched


@router.post("/simulate-stranded")
def simulate_dead_zone_stranded(
    payload: Optional[StrandedSimulationPayload] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Triggers a realistic Dead-Zone Stranded Reefer Failure on NH-275 where
    nearest_hub_road_eta_mins > remaining_thermal_budget_mins, activating Mode B
    (PCM +35% reserve, Door-Lockout, Peer-to-Peer Highway Relay, FEFO Triage / Quarantine).
    """
    if payload is None:
        payload = StrandedSimulationPayload()

    shipment = None
    if payload.shipment_id:
        shipment = db.query(Shipment).filter(Shipment.id == payload.shipment_id).first()
    elif payload.tracking_code:
        shipment = db.query(Shipment).filter(Shipment.tracking_code == payload.tracking_code).first()
    else:
        # Prefer a pharma/vaccine or critical shipment for vivid Mode B demo
        shipment = (
            db.query(Shipment)
            .filter(Shipment.status.in_(["IN_TRANSIT", "REROUTED"]))
            .order_by(Shipment.id.desc())
            .first()
        )

    if not shipment:
        raise HTTPException(status_code=404, detail="No active shipment available to simulate stranded failure.")

    now = datetime.utcnow()
    shipment.current_lat = payload.dead_zone_lat
    shipment.current_lng = payload.dead_zone_lng
    shipment.reefer_status = "FAILED"
    shipment.status = "IN_TRANSIT"

    # Inject critical reading & prediction
    reading = SensorReading(
        shipment_id=shipment.id,
        sensor_id=f"SEN-{shipment.vehicle_id[-4:]}",
        timestamp=now,
        temperature=round(payload.cabin_temp_c, 2),
        humidity=84.5,
        lat=payload.dead_zone_lat,
        lng=payload.dead_zone_lng,
        is_simulated=True,
    )
    db.add(reading)

    shap_drivers = {
        "compressor_load_pct": 4.92,
        "temp_rate_of_change": 2.41,
        "temp_distance_to_max": 1.85,
        "ambient_temp": 0.94,
        "door_open_events_last_hour": 0.31,
    }
    pred = Prediction(
        shipment_id=shipment.id,
        timestamp=now,
        excursion_probability=0.985,
        predicted_temp_30m=round(payload.cabin_temp_c + 3.4, 2),
        minutes_to_threshold=6.5,
        risk_level="CRITICAL",
        confidence_level=0.94,
        uncertainty_reason="Total compressor mechanical stall in NH-275 dead-zone; thermal acceleration confirmed",
        shap_factors_json=json.dumps(shap_drivers),
    )
    db.add(pred)

    cond = ProductConditionHistory(
        shipment_id=shipment.id,
        timestamp=now,
        condition_score=72.4 if (shipment.product and "Vaccine" in shipment.product.name or "Biologic" in shipment.product.name) else 79.8,
        cumulative_degree_hours=8.6,
        remaining_shelf_life_hours=42.0,
        risk_category="AT_RISK",
    )
    db.add(cond)

    alert = Alert(
        shipment_id=shipment.id,
        timestamp=now,
        alert_type="REEFER_FAILURE",
        severity="CRITICAL",
        message=f"DEAD-ZONE STRANDED FAILURE on {shipment.tracking_code}: Compressor stalled at {payload.cabin_temp_c:.1f}°C. Mode B Survival Protocol activated.",
        is_acknowledged=False,
    )
    db.add(alert)
    db.commit()

    facilities = db.query(ColdStorageFacility).all()
    all_shipments = db.query(Shipment).all()
    plan = _build_shipment_rescue_plan(db, shipment, facilities, all_shipments, force_stranded=True)

    # Persist Mode B Intervention Recommendation
    top_fac = plan["nearest_facilities"][0] if plan["nearest_facilities"] else None
    interv = InterventionRecommendation(
        shipment_id=shipment.id,
        facility_id=top_fac["facility_id"] if top_fac else None,
        timestamp=now,
        action_type="DISPATCH_BACKUP",
        priority="IMMEDIATE",
        rationale=plan["rationale"],
        estimated_time_minutes=plan["mode_b_stranded_protocol"]["peer_to_peer_highway_relay"]["intercept_eta_minutes"],
        distance_km=plan["mode_b_stranded_protocol"]["peer_to_peer_highway_relay"]["distance_km"],
        status="PROPOSED",
    )
    db.add(interv)
    db.commit()
    db.refresh(interv)

    return {
        "message": f"Mode B Dead-Zone Stranded Survival Protocol activated for {shipment.tracking_code}.",
        "recommendation_id": interv.id,
        "rescue_plan": plan,
    }


@router.get("/{shipment_id}/options")
def get_rescue_options_for_shipment(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    facilities = db.query(ColdStorageFacility).all()
    all_shipments = db.query(Shipment).all()
    return _build_shipment_rescue_plan(db, shipment, facilities, all_shipments)


@router.post("/{recommendation_id}/approve")
def approve_rescue_recommendation(
    recommendation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = db.query(InterventionRecommendation).filter(InterventionRecommendation.id == recommendation_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Rescue recommendation not found")

    if rec.status == "ACCEPTED":
        return {"message": "Recommendation is already approved and in execution", "status": "ACCEPTED"}

    shipment = db.query(Shipment).filter(Shipment.id == rec.shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    rec.status = "ACCEPTED"
    shipment.status = "REROUTED"

    target_facility = None
    if rec.facility_id:
        target_facility = db.query(ColdStorageFacility).filter(ColdStorageFacility.id == rec.facility_id).first()
        if target_facility and target_facility.available_capacity_tons >= 2.0:
            target_facility.available_capacity_tons = round(target_facility.available_capacity_tons - 2.0, 1)

    incident = Incident(
        shipment_id=shipment.id,
        timestamp=datetime.utcnow(),
        title=f"Rescue Plan Executed: {rec.action_type}",
        description=(
            f"Approved by {current_user.full_name} ({current_user.email}). "
            f"Shipment {shipment.tracking_code} rerouted towards "
            f"{target_facility.name if target_facility else 'authorized NH-275 relay waypoint'}. "
            f"Rationale: {rec.rationale}"
        ),
        severity="HIGH",
        status="MITIGATING",
        action_taken=f"Driver and dispatch notified. Waypoint updated to {target_facility.city if target_facility else 'Corridor Lay-by'}.",
    )
    db.add(incident)
    db.commit()

    return {
        "message": f"Rescue recommendation #{rec.id} successfully approved by {current_user.full_name}.",
        "recommendation_id": rec.id,
        "shipment_status": shipment.status,
        "assigned_facility": target_facility.name if target_facility else None,
        "new_facility_capacity_tons": target_facility.available_capacity_tons if target_facility else None,
        "incident_logged": incident.title,
    }


@router.post("/{recommendation_id}/reject")
def reject_rescue_recommendation(
    recommendation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = db.query(InterventionRecommendation).filter(InterventionRecommendation.id == recommendation_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Rescue recommendation not found")

    rec.status = "REJECTED"
    db.commit()
    return {"message": f"Recommendation #{rec.id} rejected.", "status": "REJECTED"}
