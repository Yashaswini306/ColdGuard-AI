from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from backend.database import get_db
from backend.models import ColdStorageFacility, User
from backend.schemas import ColdStorageFacilityResponse, ColdStorageFacilityCreate
from backend.auth import get_current_user, get_current_admin

router = APIRouter(prefix="/api/facilities", tags=["Cold Storage Facilities"])

@router.get("", response_model=List[ColdStorageFacilityResponse])
def list_facilities(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(ColdStorageFacility).order_by(ColdStorageFacility.id.asc()).all()

@router.post("", response_model=ColdStorageFacilityResponse, status_code=status.HTTP_201_CREATED)
def create_facility(
    facility_in: ColdStorageFacilityCreate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin)
):
    new_facility = ColdStorageFacility(
        name=facility_in.name,
        city=facility_in.city,
        lat=facility_in.lat,
        lng=facility_in.lng,
        available_capacity_tons=facility_in.available_capacity_tons,
        min_temp=facility_in.min_temp,
        max_temp=facility_in.max_temp,
        contact_phone=facility_in.contact_phone
    )
    db.add(new_facility)
    db.commit()
    db.refresh(new_facility)
    return new_facility
