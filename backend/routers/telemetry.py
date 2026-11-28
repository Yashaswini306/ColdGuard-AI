from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from backend.database import get_db
from backend.models import Shipment, SensorReading, User
from backend.schemas import SensorReadingCreate, SensorReadingResponse
from backend.services.sensor_trust import SensorTrustEngine
from backend.auth import get_current_user

router = APIRouter(prefix="/api/telemetry", tags=["Telemetry"])

@router.get("/{shipment_id}/latest", response_model=SensorReadingResponse)
def get_latest_telemetry(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    reading = (
        db.query(SensorReading)
        .filter(SensorReading.shipment_id == shipment_id)
        .order_by(SensorReading.timestamp.desc())
        .first()
    )
    if not reading:
        raise HTTPException(status_code=404, detail="No telemetry found for this shipment")
    return reading

@router.get("/{shipment_id}/history", response_model=List[SensorReadingResponse])
def get_telemetry_history(
    shipment_id: int,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    readings = (
        db.query(SensorReading)
        .filter(SensorReading.shipment_id == shipment_id)
        .order_by(SensorReading.timestamp.desc())
        .limit(limit)
        .all()
    )
    readings.reverse()
    return readings

@router.get("/{shipment_id}/trust")
def evaluate_shipment_sensor_trust(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    readings = (
        db.query(SensorReading)
        .filter(SensorReading.shipment_id == shipment_id)
        .order_by(SensorReading.timestamp.desc())
        .limit(8)
        .all()
    )
    if not readings:
        raise HTTPException(status_code=404, detail="No telemetry available to assess sensor trust")

    cur = readings[0]
    hist = readings[1:]
    hist.reverse()

    cur_dict = {"temperature": cur.temperature, "humidity": cur.humidity, "timestamp": cur.timestamp}
    hist_dicts = [{"temperature": r.temperature, "humidity": r.humidity, "timestamp": r.timestamp} for r in hist]

    res = SensorTrustEngine.evaluate_sensor_trust(cur_dict, hist_dicts)
    res["shipment_id"] = shipment_id
    res["current_temperature"] = cur.temperature
    res["current_humidity"] = cur.humidity
    return res

@router.post("/ingest", response_model=SensorReadingResponse, status_code=status.HTTP_201_CREATED)
def ingest_telemetry_reading(
    reading_in: SensorReadingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    shipment = db.query(Shipment).filter(Shipment.id == reading_in.shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    new_reading = SensorReading(
        shipment_id=reading_in.shipment_id,
        sensor_id=reading_in.sensor_id,
        timestamp=reading_in.timestamp or datetime.utcnow(),
        temperature=reading_in.temperature,
        humidity=reading_in.humidity,
        lat=reading_in.lat,
        lng=reading_in.lng,
        is_simulated=reading_in.is_simulated
    )
    db.add(new_reading)

    # Update shipment current coordinates
    shipment.current_lat = reading_in.lat
    shipment.current_lng = reading_in.lng

    db.commit()
    db.refresh(new_reading)
    return new_reading
