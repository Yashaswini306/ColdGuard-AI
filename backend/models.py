import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, ForeignKey, Boolean, Text
)
from sqlalchemy.orm import relationship
from backend.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(50), default="logistics_manager", nullable=False)  # admin | logistics_manager
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    min_temp = Column(Float, nullable=False)           # Safe lower temperature (°C)
    max_temp = Column(Float, nullable=False)           # Safe upper temperature (°C)
    optimal_temp = Column(Float, nullable=False)       # Optimal setpoint (°C)
    min_humidity = Column(Float, nullable=False)       # Relative humidity %
    max_humidity = Column(Float, nullable=False)
    shelf_life_hours = Column(Float, nullable=False)   # Nominal shelf life at optimal temperature
    q10_factor = Column(Float, default=2.0)            # Arrhenius/Q10 biological quality decay factor
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    shipments = relationship("Shipment", back_populates="product")

class ColdStorageFacility(Base):
    __tablename__ = "cold_storage_facilities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    city = Column(String(100), nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    available_capacity_tons = Column(Float, nullable=False)
    min_temp = Column(Float, nullable=False)
    max_temp = Column(Float, nullable=False)
    contact_phone = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    interventions = relationship("InterventionRecommendation", back_populates="facility")

class Shipment(Base):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)
    tracking_code = Column(String(50), unique=True, index=True, nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    origin_name = Column(String(100), nullable=False)
    origin_lat = Column(Float, nullable=False)
    origin_lng = Column(Float, nullable=False)
    dest_name = Column(String(100), nullable=False)
    dest_lat = Column(Float, nullable=False)
    dest_lng = Column(Float, nullable=False)
    current_lat = Column(Float, nullable=False)
    current_lng = Column(Float, nullable=False)
    departure_time = Column(DateTime, nullable=False)
    eta = Column(DateTime, nullable=False)
    status = Column(String(50), default="IN_TRANSIT")  # IN_TRANSIT | REROUTED | DELIVERED | COMPROMISED
    initial_quality_score = Column(Float, default=100.0)
    vehicle_id = Column(String(50), nullable=False)
    reefer_status = Column(String(50), default="NORMAL") # NORMAL | DEGRADED | FAILED | CRITICAL
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    product = relationship("Product", back_populates="shipments")
    sensor_readings = relationship("SensorReading", back_populates="shipment", cascade="all, delete-orphan")
    predictions = relationship("Prediction", back_populates="shipment", cascade="all, delete-orphan")
    condition_history = relationship("ProductConditionHistory", back_populates="shipment", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="shipment", cascade="all, delete-orphan")
    incidents = relationship("Incident", back_populates="shipment", cascade="all, delete-orphan")
    interventions = relationship("InterventionRecommendation", back_populates="shipment", cascade="all, delete-orphan")

class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id = Column(Integer, primary_key=True, index=True)
    shipment_id = Column(Integer, ForeignKey("shipments.id"), index=True, nullable=False)
    sensor_id = Column(String(50), nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True, nullable=False)
    temperature = Column(Float, nullable=False)
    humidity = Column(Float, nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    is_simulated = Column(Boolean, default=True)

    shipment = relationship("Shipment", back_populates="sensor_readings")

class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    shipment_id = Column(Integer, ForeignKey("shipments.id"), index=True, nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True, nullable=False)
    excursion_probability = Column(Float, nullable=False)   # 0.0 to 1.0 probability of violation in 30 min
    predicted_temp_30m = Column(Float, nullable=False)      # Predicted temp in 30 mins
    minutes_to_threshold = Column(Float, nullable=True)     # Estimated time to breach threshold (minutes)
    risk_level = Column(String(50), nullable=False)         # LOW | MEDIUM | HIGH | CRITICAL
    confidence_level = Column(Float, default=0.95)          # Model confidence score
    uncertainty_reason = Column(String(255), nullable=True) # Explains if epistemic/aleatoric uncertainty exists
    shap_factors_json = Column(Text, nullable=True)         # Serialized JSON dict of top SHAP drivers

    shipment = relationship("Shipment", back_populates="predictions")

class ProductConditionHistory(Base):
    __tablename__ = "product_condition_history"

    id = Column(Integer, primary_key=True, index=True)
    shipment_id = Column(Integer, ForeignKey("shipments.id"), index=True, nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True, nullable=False)
    condition_score = Column(Float, nullable=False)          # 0 to 100 quality score
    cumulative_degree_hours = Column(Float, default=0.0)     # Thermal abuse integral (°C · hours above max_temp)
    remaining_shelf_life_hours = Column(Float, nullable=False)
    risk_category = Column(String(50), nullable=False)       # OPTIMAL | ACCEPTABLE | AT_RISK | SPOILED

    shipment = relationship("Shipment", back_populates="condition_history")

class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    shipment_id = Column(Integer, ForeignKey("shipments.id"), index=True, nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True, nullable=False)
    alert_type = Column(String(50), nullable=False)   # TEMP_SPIKE | SENSOR_FAULT | REEFER_FAILURE | SHELF_LIFE_CRITICAL
    severity = Column(String(50), nullable=False)     # INFO | WARNING | CRITICAL
    message = Column(Text, nullable=False)
    is_acknowledged = Column(Boolean, default=False)
    resolved_at = Column(DateTime, nullable=True)

    shipment = relationship("Shipment", back_populates="alerts")

class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    shipment_id = Column(Integer, ForeignKey("shipments.id"), index=True, nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True, nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    severity = Column(String(50), nullable=False)     # MEDIUM | HIGH | CRITICAL
    status = Column(String(50), default="OPEN")       # OPEN | MITIGATING | RESOLVED | CLOSED
    action_taken = Column(Text, nullable=True)

    shipment = relationship("Shipment", back_populates="incidents")

class InterventionRecommendation(Base):
    __tablename__ = "intervention_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    shipment_id = Column(Integer, ForeignKey("shipments.id"), index=True, nullable=False)
    facility_id = Column(Integer, ForeignKey("cold_storage_facilities.id"), nullable=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True, nullable=False)
    action_type = Column(String(50), nullable=False)  # REROUTE_FACILITY | ADJUST_SETPOINT | EXPEDITE | INSPECT_DOOR
    priority = Column(String(50), nullable=False)     # IMMEDIATE | HIGH | MEDIUM | LOW
    rationale = Column(Text, nullable=False)
    estimated_time_minutes = Column(Float, nullable=True)
    distance_km = Column(Float, nullable=True)
    status = Column(String(50), default="PROPOSED")   # PROPOSED | ACCEPTED | REJECTED | EXECUTED

    shipment = relationship("Shipment", back_populates="interventions")
    facility = relationship("ColdStorageFacility", back_populates="interventions")
