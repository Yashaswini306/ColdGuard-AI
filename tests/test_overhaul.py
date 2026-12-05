import os
import sys
import json
from io import BytesIO
from datetime import datetime
import pandas as pd
from fastapi import UploadFile

sys.path.insert(0, os.path.abspath("."))

from database.seed import seed_database
from backend.database import SessionLocal
from backend.models import User, Shipment
from backend.routing import get_nh275_corridor_route, get_road_route
from backend.routers import auth, dashboard, shipments, rescue, analytics, simulator
from ml.kinetics import CARGO_PROFILES, arrhenius_rate_per_hour, compute_arrhenius_telemetry_budget
from ml.feature_builder import prepare_external_dataframe


def run_overhaul_tests():
    print("=" * 72)
    print("COLDGUARD AI ENTERPRISE OVERHAUL VERIFICATION SUITE")
    print("=" * 72)

    seed_database()

    # 1. Verify Arrhenius Kinetics
    k_opt = arrhenius_rate_per_hour(4.0, 4.0, 68000.0, 480.0, 8.0)
    k_hot = arrhenius_rate_per_hour(14.0, 4.0, 68000.0, 480.0, 8.0)
    assert k_hot > k_opt * 3.0, "Arrhenius rate must accelerate strongly above max safe temperature"
    budget = compute_arrhenius_telemetry_budget(
        readings=[{"temperature": 4.0, "timestamp": datetime.utcnow()}],
        optimal_temp_c=4.0,
        min_safe_temp_c=2.0,
        max_safe_temp_c=8.0,
        nominal_shelf_life_hours=480.0,
        activation_energy_j_mol=68000.0,
    )
    assert 99.0 <= budget["remaining_potency_pct"] <= 100.0
    assert len(budget["decay_curve"]) == 9
    print(f"[PASS 1] Arrhenius Kinetics verified across profiles ({len(CARGO_PROFILES)} profiles, k_hot/k_opt={k_hot/k_opt:.2f}x)")

    # 2. Verify OSRM Road Routing
    corridor = get_nh275_corridor_route()
    assert corridor["distance_km"] > 100.0
    assert len(corridor["coordinates"]) >= 2
    print(f"[PASS 2] OSRM Corridor Route: {corridor['distance_km']} km, {corridor['duration_minutes']} min ({corridor['source']})")

    # 3. Verify Kaggle Auto-Mapping
    kaggle_df = pd.DataFrame({
        "Timestamp": ["2026-12-05 08:00:00", "2026-12-05 08:15:00", "2026-12-05 08:30:00"],
        "IoT Temperature": [3.5, 6.8, 11.2],
        "humidity": [55.0, 60.0, 64.0],
        "Vehicle GPS Latitude": [12.9716, 12.8016, 12.6518],
        "Vehicle GPS Longitude": [77.5946, 77.3828, 77.2089],
        "Risk Classification": ["Low Risk", "Moderate Risk", "High Risk"],
    })
    mapped, meta = prepare_external_dataframe(kaggle_df, cargo_profile="vaccines", return_metadata=True)
    assert len(mapped) == 3
    assert meta["has_gps"] and meta["has_timestamp"] and meta["has_risk_label"]
    print("[PASS 3] Kaggle Dataset Auto-Mapper verified (GPS + Timestamp + Risk Classification mapped)")

    # 4. Verify ML Metrics Endpoint
    metrics_res = analytics.get_ml_benchmark_metrics()
    assert "benchmark_metrics" in metrics_res
    assert metrics_res["benchmark_metrics"]["holdout_validation"]["classifier_roc_auc"] > 0.90
    print(f"[PASS 4] /api/ml/metrics verified (ROC-AUC={metrics_res['benchmark_metrics']['holdout_validation']['classifier_roc_auc']})")

    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.email == "admin@coldguard.ai").first()
        assert admin is not None

        # 5. Verify Dashboard KPIs & OSRM Polylines
        kpis = dashboard.get_dashboard_kpis(db=db, current_user=admin)
        assert len(kpis["corridor_overview"]["corridor_polyline"]) >= 2
        print(f"[PASS 5] /api/dashboard/kpis verified ({kpis['total_active_shipments']} active reefers)")

        # 6. Verify Digital Twin & What-If Kinetics
        s1 = db.query(Shipment).first()
        twin = shipments.get_shipment_digital_twin(shipment_id=s1.id, db=db, current_user=admin)
        assert "zones" in twin and "compliance_certificate" in twin
        whatif = analytics.simulate_what_if(
            payload=analytics.WhatIfPayload(
                shipment_id=s1.id,
                traffic_delay_mins=90.0,
                ambient_heat_spike_c=10.0,
                eco_cycling_enabled=True,
            ),
            db=db,
            current_user=admin,
        )
        assert whatif["remaining_potency_pct"] < 100.0
        print(f"[PASS 6] Digital Twin & What-If Kinetics verified (SHA-256={twin['compliance_certificate']['sha256_hash'][:12]}...)")

        # 7. Verify Mode B Dead-Zone Stranded Simulation & Dual-Mode Rescue
        stranded_res = rescue.simulate_dead_zone_stranded(
            payload=rescue.StrandedSimulationPayload(shipment_id=s1.id, cabin_temp_c=10.5),
            db=db,
            current_user=admin,
        )
        plan = stranded_res["rescue_plan"]
        assert plan["rescue_mode"] == "DEAD_ZONE_STRANDED_SURVIVAL"
        assert plan["mode_b_stranded_protocol"]["activated"] is True
        assert plan["mode_b_stranded_protocol"]["onboard_thermal_preservation"]["extended_survival_mins"] > plan["remaining_thermal_budget_mins"]
        print(f"[PASS 7] Mode B Dead-Zone Stranded Survival verified (PCM extended {plan['remaining_thermal_budget_mins']}m -> {plan['mode_b_stranded_protocol']['onboard_thermal_preservation']['extended_survival_mins']}m)")

        # 8. Verify ESG & SLA Adjudication Ledger
        esg = analytics.get_esg_and_sla_ledger(db=db, current_user=admin)
        assert esg["summary"]["total_co2e_prevented_kg"] >= 0
        assert len(esg["sla_liability_ledger"]) >= 1
        print(f"[PASS 8] ESG & SLA Ledger verified (CO2e={esg['summary']['total_co2e_prevented_kg']} kg, ₹{esg['summary']['rescued_cargo_value_inr']})")

        # 9. Verify Simulator Thermal Drift
        drift = simulator.simulate_thermal_drift(
            payload=simulator.DriftTriggerPayload(tracking_code="CG-BLR-MYS-001"),
            db=db,
            current_user=admin,
        )
        assert drift["tick_count"] >= 1
        print(f"[PASS 9] Thermal Drift Simulator verified (Tick #{drift['tick_count']})")

    finally:
        db.close()

    print("\nALL 9 ENTERPRISE OVERHAUL CHECKS PASSED!")


if __name__ == "__main__":
    run_overhaul_tests()
