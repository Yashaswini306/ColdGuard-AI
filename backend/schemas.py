from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

# ----------------- Auth & User Schemas -----------------
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    user_id: int
    full_name: str
    email: str

class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: str = "logistics_manager"

class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- Product Schemas -----------------
class ProductBase(BaseModel):
    name: str
    min_temp: float
    max_temp: float
    optimal_temp: float
    min_humidity: float
    max_humidity: float
    shelf_life_hours: float
    q10_factor: float = 2.0

class ProductCreate(ProductBase):
    pass

class ProductResponse(ProductBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- Facility Schemas -----------------
class ColdStorageFacilityBase(BaseModel):
    name: str
    city: str
    lat: float
    lng: float
    available_capacity_tons: float
    min_temp: float
    max_temp: float
    contact_phone: str

class ColdStorageFacilityCreate(ColdStorageFacilityBase):
    pass

class ColdStorageFacilityResponse(ColdStorageFacilityBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- Sensor Readings -----------------
class SensorReadingBase(BaseModel):
    sensor_id: str
    temperature: float
    humidity: float
    lat: float
    lng: float
    is_simulated: bool = True

class SensorReadingCreate(SensorReadingBase):
    shipment_id: int
    timestamp: Optional[datetime] = None

class SensorReadingResponse(SensorReadingBase):
    id: int
    shipment_id: int
    timestamp: datetime

    class Config:
        from_attributes = True

# ----------------- ML Predictions -----------------
class PredictionResponse(BaseModel):
    id: int
    shipment_id: int
    timestamp: datetime
    excursion_probability: float
    predicted_temp_30m: float
    minutes_to_threshold: Optional[float]
    risk_level: str
    confidence_level: float
    uncertainty_reason: Optional[str]
    shap_factors_json: Optional[str]

    class Config:
        from_attributes = True

# ----------------- Condition History -----------------
class ProductConditionHistoryResponse(BaseModel):
    id: int
    shipment_id: int
    timestamp: datetime
    condition_score: float
    cumulative_degree_hours: float
    remaining_shelf_life_hours: float
    risk_category: str

    class Config:
        from_attributes = True

# ----------------- Alerts & Incidents -----------------
class AlertResponse(BaseModel):
    id: int
    shipment_id: int
    timestamp: datetime
    alert_type: str
    severity: str
    message: str
    is_acknowledged: bool
    resolved_at: Optional[datetime]

    class Config:
        from_attributes = True

class IncidentResponse(BaseModel):
    id: int
    shipment_id: int
    timestamp: datetime
    title: str
    description: str
    severity: str
    status: str
    action_taken: Optional[str]

    class Config:
        from_attributes = True

# ----------------- Interventions -----------------
class InterventionRecommendationResponse(BaseModel):
    id: int
    shipment_id: int
    facility_id: Optional[int]
    timestamp: datetime
    action_type: str
    priority: str
    rationale: str
    estimated_time_minutes: Optional[float]
    distance_km: Optional[float]
    status: str
    facility: Optional[ColdStorageFacilityResponse] = None

    class Config:
        from_attributes = True

# ----------------- Shipment Schemas -----------------
class ShipmentBase(BaseModel):
    tracking_code: str
    product_id: int
    origin_name: str
    origin_lat: float
    origin_lng: float
    dest_name: str
    dest_lat: float
    dest_lng: float
    current_lat: float
    current_lng: float
    departure_time: datetime
    eta: datetime
    status: str = "IN_TRANSIT"
    initial_quality_score: float = 100.0
    vehicle_id: str
    reefer_status: str = "NORMAL"

class ShipmentCreate(ShipmentBase):
    pass

class ShipmentResponse(ShipmentBase):
    id: int
    created_at: datetime
    product: Optional[ProductResponse] = None

    class Config:
        from_attributes = True

class ShipmentDetailResponse(ShipmentResponse):
    sensor_readings: List[SensorReadingResponse] = []
    predictions: List[PredictionResponse] = []
    condition_history: List[ProductConditionHistoryResponse] = []
    alerts: List[AlertResponse] = []
    incidents: List[IncidentResponse] = []
    interventions: List[InterventionRecommendationResponse] = []

    class Config:
        from_attributes = True

# ----------------- ML Inference DTO -----------------
class MLInferencePayload(BaseModel):
    current_temp: float
    current_humidity: float
    temp_rate_of_change: float = 0.0          # °C per minute
    humidity_rate_of_change: float = 0.0      # % per minute
    ambient_temp: float = 28.0                # Ambient outside temp (°C)
    compressor_load_pct: float = 65.0         # 0 - 100%
    door_open_events_last_hour: int = 0
    sensor_reading_jitter: float = 0.05
    product_min_temp: float = 0.0
    product_max_temp: float = 4.0
    transit_duration_hours: float = 2.0
