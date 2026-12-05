import datetime
import json
from sqlalchemy.orm import Session
from backend.database import SessionLocal, engine, Base
from backend.models import (
    User, Product, ColdStorageFacility, Shipment, SensorReading,
    Prediction, ProductConditionHistory, Alert, Incident, InterventionRecommendation
)
from backend.auth import get_password_hash

def seed_database():
    print("Creating all database tables...")
    Base.metadata.create_all(bind=engine)

    db: Session = SessionLocal()
    try:
        # 1. Seed Users
        if db.query(User).count() == 0:
            print("Seeding initial users...")
            admin_user = User(
                email="admin@coldguard.ai",
                hashed_password=get_password_hash("Admin@123"),
                full_name="Chief Cold Chain Director",
                role="admin"
            )
            manager_user = User(
                email="manager@coldguard.ai",
                hashed_password=get_password_hash("Manager@123"),
                full_name="Karnataka Logistics Operations Manager",
                role="logistics_manager"
            )
            db.add_all([admin_user, manager_user])
            db.commit()
            print("Users seeded successfully.")

        # 2. Seed Products (Ensure canonical profiles exist)
        canonical_products = [
            {
                "name": "Fresh Strawberries",
                "min_temp": 0.0,
                "max_temp": 4.0,
                "optimal_temp": 1.0,
                "min_humidity": 90.0,
                "max_humidity": 95.0,
                "shelf_life_hours": 168.0,
                "q10_factor": 2.2,
            },
            {
                "name": "Alphonso Mangoes",
                "min_temp": 10.0,
                "max_temp": 13.0,
                "optimal_temp": 12.0,
                "min_humidity": 85.0,
                "max_humidity": 90.0,
                "shelf_life_hours": 336.0,
                "q10_factor": 2.0,
            },
            {
                "name": "Pasteurized Fresh Dairy",
                "min_temp": 1.0,
                "max_temp": 4.0,
                "optimal_temp": 2.0,
                "min_humidity": 60.0,
                "max_humidity": 75.0,
                "shelf_life_hours": 240.0,
                "q10_factor": 2.5,
            },
            {
                "name": "Vaccines / Insulin (2°C–8°C)",
                "min_temp": 2.0,
                "max_temp": 8.0,
                "optimal_temp": 4.0,
                "min_humidity": 45.0,
                "max_humidity": 65.0,
                "shelf_life_hours": 480.0,
                "q10_factor": 2.6,
            },
            {
                "name": "mRNA / Ultra-Cold Biologics",
                "min_temp": -25.0,
                "max_temp": -15.0,
                "optimal_temp": -20.0,
                "min_humidity": 35.0,
                "max_humidity": 55.0,
                "shelf_life_hours": 720.0,
                "q10_factor": 3.1,
            },
        ]
        for p_data in canonical_products:
            if not db.query(Product).filter(Product.name == p_data["name"]).first():
                db.add(Product(**p_data))
        db.commit()

        # 3. Seed Cold Storage Facilities (Bengaluru -> Mysuru Corridor)
        if db.query(ColdStorageFacility).count() == 0:
            print("Seeding Bengaluru-Mysuru Expressway Cold Storage Facilities...")
            facilities = [
                ColdStorageFacility(
                    name="Bengaluru Central Agro-Cold Terminal",
                    city="Bengaluru",
                    lat=12.9716,
                    lng=77.5946,
                    available_capacity_tons=65.0,
                    min_temp=-20.0,
                    max_temp=15.0,
                    contact_phone="+91-80-2234-5678"
                ),
                ColdStorageFacility(
                    name="Bidadi Industrial Cool Vaults",
                    city="Bidadi",
                    lat=12.8016,
                    lng=77.3828,
                    available_capacity_tons=38.5,
                    min_temp=-10.0,
                    max_temp=12.0,
                    contact_phone="+91-80-2856-1122"
                ),
                ColdStorageFacility(
                    name="Ramanagara Agro-Silk Cold Preservation Depot",
                    city="Ramanagara",
                    lat=12.7209,
                    lng=77.2799,
                    available_capacity_tons=28.0,
                    min_temp=-5.0,
                    max_temp=15.0,
                    contact_phone="+91-8113-224455"
                ),
                ColdStorageFacility(
                    name="Maddur Rapid Chilling & Storage Unit",
                    city="Maddur",
                    lat=12.5844,
                    lng=77.0450,
                    available_capacity_tons=22.0,
                    min_temp=0.0,
                    max_temp=10.0,
                    contact_phone="+91-8232-233445"
                ),
                ColdStorageFacility(
                    name="Mandya Sugar & Fresh Harvest Cold Hub",
                    city="Mandya",
                    lat=12.5218,
                    lng=76.8951,
                    available_capacity_tons=45.0,
                    min_temp=-18.0,
                    max_temp=12.0,
                    contact_phone="+91-8232-244556"
                ),
                ColdStorageFacility(
                    name="Mysuru Royal Cold Logistics Park",
                    city="Mysuru",
                    lat=12.2958,
                    lng=76.6394,
                    available_capacity_tons=75.0,
                    min_temp=-25.0,
                    max_temp=15.0,
                    contact_phone="+91-821-2556677"
                )
            ]
            db.add_all(facilities)
            db.commit()
            print("Corridor cold storage facilities seeded successfully.")

        # 4. Seed Shipments & Initial Telemetry
        if db.query(Shipment).count() == 0:
            print("Seeding representative shipments along the corridor...")
            strawberry = db.query(Product).filter(Product.name == "Fresh Strawberries").first()
            mango = db.query(Product).filter(Product.name == "Alphonso Mangoes").first()
            dairy = db.query(Product).filter(Product.name == "Pasteurized Fresh Dairy").first()
            facility_maddur = db.query(ColdStorageFacility).filter(ColdStorageFacility.city == "Maddur").first()

            now = datetime.datetime.utcnow()

            # Shipment 1: Active At-Risk Shipment (Strawberries experiencing mild temperature creep near Ramanagara)
            shipment1 = Shipment(
                tracking_code="CG-BLR-MYS-001",
                product_id=strawberry.id,
                origin_name="Bengaluru Distribution Hub",
                origin_lat=12.9716,
                origin_lng=77.5946,
                dest_name="Mysuru Supermarket Hub",
                dest_lat=12.2958,
                dest_lng=76.6394,
                current_lat=12.6850,
                current_lng=77.2000,
                departure_time=now - datetime.timedelta(hours=1, minutes=45),
                eta=now + datetime.timedelta(hours=1, minutes=15),
                status="IN_TRANSIT",
                initial_quality_score=98.5,
                vehicle_id="KA-01-MJ-4412",
                reefer_status="DEGRADED"
            )

            # Shipment 2: Nominal Safe Shipment (Dairy departing Bidadi)
            shipment2 = Shipment(
                tracking_code="CG-BLR-MYS-002",
                product_id=dairy.id,
                origin_name="Bengaluru Central Agro-Cold Terminal",
                origin_lat=12.9716,
                origin_lng=77.5946,
                dest_name="Mysuru Royal Cold Logistics Park",
                dest_lat=12.2958,
                dest_lng=76.6394,
                current_lat=12.8016,
                current_lng=77.3828,
                departure_time=now - datetime.timedelta(minutes=40),
                eta=now + datetime.timedelta(hours=2, minutes=10),
                status="IN_TRANSIT",
                initial_quality_score=99.2,
                vehicle_id="KA-42-TR-8819",
                reefer_status="NORMAL"
            )

            # Shipment 3: Critical Excursion Shipment (Mangoes near Maddur facing reefer compressor stall)
            shipment3 = Shipment(
                tracking_code="CG-BLR-MYS-003",
                product_id=mango.id,
                origin_name="Bengaluru Distribution Hub",
                origin_lat=12.9716,
                origin_lng=77.5946,
                dest_name="Mysuru Royal Cold Logistics Park",
                dest_lat=12.2958,
                dest_lng=76.6394,
                current_lat=12.5920,
                current_lng=77.0600,
                departure_time=now - datetime.timedelta(hours=2, minutes=10),
                eta=now + datetime.timedelta(minutes=50),
                status="IN_TRANSIT",
                initial_quality_score=95.0,
                vehicle_id="KA-09-CD-3301",
                reefer_status="CRITICAL"
            )

            db.add_all([shipment1, shipment2, shipment3])
            db.commit()

            # Seed telemetry readings for Shipment 1
            temps_s1 = [1.5, 1.8, 2.1, 2.7, 3.4, 4.2, 5.1]
            for idx, temp in enumerate(temps_s1):
                read_time = now - datetime.timedelta(minutes=(len(temps_s1) - idx) * 15)
                reading = SensorReading(
                    shipment_id=shipment1.id,
                    sensor_id="SEN-BLE-401",
                    timestamp=read_time,
                    temperature=temp,
                    humidity=91.0 - (idx * 0.3),
                    lat=12.9716 - (idx * 0.04),
                    lng=77.5946 - (idx * 0.05),
                    is_simulated=True
                )
                db.add(reading)

            # Add latest prediction for Shipment 1
            shap_dict = {
                "temp_rate_of_change": 0.42,
                "current_temp": 0.38,
                "compressor_load_pct": -0.15,
                "door_open_events": 0.12,
                "ambient_temp": 0.08
            }
            pred1 = Prediction(
                shipment_id=shipment1.id,
                timestamp=now,
                excursion_probability=0.88,
                predicted_temp_30m=6.8,
                minutes_to_threshold=18.5,
                risk_level="HIGH",
                confidence_level=0.92,
                uncertainty_reason="Mild sensor jitter detected; temperature trajectory confirmed by thermal momentum",
                shap_factors_json=json.dumps(shap_dict)
            )
            db.add(pred1)

            # Condition history for Shipment 1
            cond1 = ProductConditionHistory(
                shipment_id=shipment1.id,
                timestamp=now,
                condition_score=87.4,
                cumulative_degree_hours=0.35,
                remaining_shelf_life_hours=134.2,
                risk_category="AT_RISK"
            )
            db.add(cond1)

            # Alert for Shipment 1
            alert1 = Alert(
                shipment_id=shipment1.id,
                timestamp=now - datetime.timedelta(minutes=10),
                alert_type="TEMP_SPIKE",
                severity="WARNING",
                message="Temperature exceeded safe threshold (4.0°C), current: 5.1°C with +0.06°C/min slope.",
                is_acknowledged=False
            )
            db.add(alert1)

            # Recommended rescue intervention for Shipment 1
            intervention1 = InterventionRecommendation(
                shipment_id=shipment1.id,
                facility_id=facility_maddur.id,
                timestamp=now,
                action_type="REROUTE_FACILITY",
                priority="HIGH",
                rationale="Predicted excursion probability is 88%. Diverting to Maddur Rapid Chilling Unit (12.4 km) preserves $4,800 perishable cargo before irreversible cellular degradation.",
                estimated_time_minutes=16.0,
                distance_km=12.4,
                status="PROPOSED"
            )
            db.add(intervention1)

            # Readings & prediction for Shipment 2 (Nominal)
            reading2 = SensorReading(
                shipment_id=shipment2.id,
                sensor_id="SEN-BLE-502",
                timestamp=now,
                temperature=2.2,
                humidity=68.5,
                lat=12.8016,
                lng=77.3828,
                is_simulated=True
            )
            pred2 = Prediction(
                shipment_id=shipment2.id,
                timestamp=now,
                excursion_probability=0.04,
                predicted_temp_30m=2.3,
                minutes_to_threshold=None,
                risk_level="LOW",
                confidence_level=0.98,
                uncertainty_reason=None,
                shap_factors_json=json.dumps({"current_temp": -0.45, "temp_rate_of_change": -0.30})
            )
            cond2 = ProductConditionHistory(
                shipment_id=shipment2.id,
                timestamp=now,
                condition_score=99.0,
                cumulative_degree_hours=0.0,
                remaining_shelf_life_hours=238.0,
                risk_category="OPTIMAL"
            )
            db.add_all([reading2, pred2, cond2])

            db.commit()
            print("Shipments, telemetry, predictions, and rescue plans seeded successfully.")

        # Ensure CG-BLR-MYS-004 (Vaccines / Insulin) exists for Pharma & Multi-Zone Digital Twin
        if not db.query(Shipment).filter(Shipment.tracking_code == "CG-BLR-MYS-004").first():
            vaccines = db.query(Product).filter(Product.name == "Vaccines / Insulin (2°C–8°C)").first()
            if vaccines:
                now = datetime.datetime.utcnow()
                shipment4 = Shipment(
                    tracking_code="CG-BLR-MYS-004",
                    product_id=vaccines.id,
                    origin_name="Bengaluru Biotech Cold Vault",
                    origin_lat=12.9716,
                    origin_lng=77.5946,
                    dest_name="Mysuru District Medical Depot",
                    dest_lat=12.2958,
                    dest_lng=76.6394,
                    current_lat=12.7110,
                    current_lng=77.2680,
                    departure_time=now - datetime.timedelta(hours=1, minutes=10),
                    eta=now + datetime.timedelta(hours=1, minutes=30),
                    status="IN_TRANSIT",
                    initial_quality_score=99.6,
                    vehicle_id="KA-01-PH-7720",
                    reefer_status="NORMAL",
                )
                db.add(shipment4)
                db.commit()
                db.add(SensorReading(
                    shipment_id=shipment4.id,
                    sensor_id="SEN-PH-7720",
                    timestamp=now,
                    temperature=4.1,
                    humidity=54.0,
                    lat=12.7110,
                    lng=77.2680,
                    is_simulated=True,
                ))
                db.add(Prediction(
                    shipment_id=shipment4.id,
                    timestamp=now,
                    excursion_probability=0.06,
                    predicted_temp_30m=4.2,
                    minutes_to_threshold=None,
                    risk_level="LOW",
                    confidence_level=0.96,
                    uncertainty_reason="Nominal thermal reading; high confidence prediction",
                    shap_factors_json=json.dumps({"current_temp": -0.52, "compressor_load_pct": -0.35, "temp_rate_of_change": -0.18}),
                ))
                db.commit()

        print("Database seeding completed cleanly!")
    except Exception as e:
        db.rollback()
        print(f"Error during seeding: {e}")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
