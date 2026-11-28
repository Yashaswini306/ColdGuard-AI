from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from backend.database import get_db
from backend.models import Alert, Incident, User
from backend.schemas import AlertResponse, IncidentResponse
from backend.auth import get_current_user

router = APIRouter(prefix="/api/alerts", tags=["Alerts & Incidents"])

@router.get("", response_model=List[AlertResponse])
def list_alerts(
    is_acknowledged: Optional[bool] = None,
    severity: Optional[str] = None,
    shipment_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Alert)
    if is_acknowledged is not None:
        query = query.filter(Alert.is_acknowledged == is_acknowledged)
    if severity:
        query = query.filter(Alert.severity == severity)
    if shipment_id:
        query = query.filter(Alert.shipment_id == shipment_id)
    return query.order_by(Alert.timestamp.desc()).all()

@router.post("/{alert_id}/acknowledge", response_model=AlertResponse)
def acknowledge_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.is_acknowledged = True
    alert.resolved_at = datetime.utcnow()
    db.commit()
    db.refresh(alert)
    return alert

@router.get("/incidents", response_model=List[IncidentResponse])
def list_incidents(
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Incident)
    if status_filter:
        query = query.filter(Incident.status == status_filter)
    return query.order_by(Incident.timestamp.desc()).all()

@router.post("/incidents/{incident_id}/resolve", response_model=IncidentResponse)
def resolve_incident(
    incident_id: int,
    action_notes: str = Query("Resolved by logistics controller"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")

    inc.status = "RESOLVED"
    inc.action_taken = f"{action_notes} (Logged by {current_user.full_name})"
    db.commit()
    db.refresh(inc)
    return inc
