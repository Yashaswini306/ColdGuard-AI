import os
import sys
import json
from datetime import datetime

sys.path.insert(0, os.path.abspath("."))

from backend.database import SessionLocal
from backend.models import User, Shipment, Product, ColdStorageFacility
from backend.schemas import UserLogin, MLInferencePayload, SensorReadingCreate
from backend.routers import (
    auth, dashboard, shipments, telemetry, predictions, rescue, facilities, alerts, simulator
)

def run_direct_tests():
    print("="*70)
    print("STARTING COLDGUARD AI DIRECT BACKEND INTEGRATION TEST SUITE")
    print("="*70)

    db = SessionLocal()
    try:
        # 1. Test Authentication
        admin_user = db.query(User).filter(User.email == "admin@coldguard.ai").first()
        assert admin_user is not None, "Admin user must exist in seeded DB"
        print(f"[TEST 1] Admin User Found: {admin_user.full_name} ({admin_user.role})")

        login_res = auth.login(login_data=UserLogin(email="admin@coldguard.ai", password="Admin@123"), form_data=None, db=db)
        assert login_res["access_token"] is not None
        print(f"[TEST 1 PASSED] Auth Login -> Token generated: {login_res['access_token'][:20]}...")

        me_res = auth.get_me(current_user=admin_user)
        assert me_res.email == "admin@coldguard.ai"
        print(f"[TEST 1 PASSED] Auth Me -> {me_res.email} verified.")

        # 2. Test Dashboard KPIs
        kpis = dashboard.get_dashboard_kpis(db=db, current_user=admin_user)
        assert kpis["total_active_shipments"] >= 3
        print(f"[TEST 2 PASSED] Dashboard KPIs -> Total Active: {kpis['total_active_shipments']}, "
              f"Compliance: {kpis['coldchain_compliance_rate_pct']}%, Avg Trust: {kpis['average_sensor_trust_score']}/100")

        # 3. Test DPCB Isothermal Comparison (Unique Feature 2)
        dpcb = dashboard.get_dpcb_isothermal_demonstration(db=db, current_user=admin_user)
        assert dpcb["current_instantaneous_temp"] == 5.0
        assert dpcb["remaining_budget_gap_hours"] > 0
        print(f"[TEST 3 PASSED] DPCB Isothermal Engine -> Remaining Budget Gap: {dpcb['remaining_budget_gap_hours']} hours.")
        print(f"   Shipment A: {dpcb['shipment_a']['condition_score']}% condition, {dpcb['shipment_a']['remaining_shelf_life_hours']}h left")
        print(f"   Shipment B: {dpcb['shipment_b']['condition_score']}% condition, {dpcb['shipment_b']['remaining_shelf_life_hours']}h left")
        print(f"   Narrative: {dpcb['scientific_narrative']}")

        # 4. Test Shipments List & Details
        all_shipments = shipments.list_shipments(status_filter=None, product_id=None, db=db, current_user=admin_user)
        assert len(all_shipments) >= 3
        s1 = all_shipments[0]
        print(f"[TEST 4 PASSED] Shipments List -> Found {len(all_shipments)} shipments. First: {s1.tracking_code}")

        detail = shipments.get_shipment_detail(shipment_id=s1.id, db=db, current_user=admin_user)
        assert detail.id == s1.id
        print(f"[TEST 4 PASSED] Shipment Detail -> {detail.tracking_code} ({detail.product.name}) with {len(detail.sensor_readings)} telemetry readings.")

        # Report exports
        json_report = shipments.export_shipment_report(shipment_id=s1.id, format="json", db=db, current_user=admin_user)
        assert "shipment" in json_report and "latest_condition" in json_report
        csv_report = shipments.export_shipment_report(shipment_id=s1.id, format="csv", db=db, current_user=admin_user)
        assert "Timestamp,Sensor_ID" in csv_report.body.decode("utf-8")
        print("[TEST 4 PASSED] Shipment Reports -> Both JSON and CSV reports exported successfully.")

        # 5. Test Telemetry & Sensor Trust (Unique Feature 3)
        latest_telemetry = telemetry.get_latest_telemetry(shipment_id=s1.id, db=db, current_user=admin_user)
        assert latest_telemetry.temperature is not None
        print(f"[TEST 5 PASSED] Latest Telemetry -> Temp: {latest_telemetry.temperature}°C, Humidity: {latest_telemetry.humidity}%")

        trust = telemetry.evaluate_shipment_sensor_trust(shipment_id=s1.id, db=db, current_user=admin_user)
        assert "sensor_health_score" in trust
        print(f"[TEST 5 PASSED] Sensor Trust Engine -> Health Score: {trust['sensor_health_score']}/100, Status: {trust['data_quality_status']}, Confidence: {trust['prediction_confidence']}")
        print(f"   Trust Reasons: {trust['reasons']}")

        # 6. Test Predictions & Real SHAP
        pred = predictions.get_latest_prediction_with_shap(shipment_id=s1.id, db=db, current_user=admin_user)
        assert "excursion_probability" in pred and "shap_factors" in pred
        print(f"[TEST 6 PASSED] ML Prediction -> Excursion Proba: {pred['excursion_probability']}, Predicted 30m: {pred['predicted_temp_30m']}°C, Risk: {pred['risk_level']}")
        print(f"   Top SHAP Explanations: {pred['shap_factors']}")

        # Custom ML evaluation test
        custom_payload = MLInferencePayload(
            current_temp=3.9,
            current_humidity=91.0,
            temp_rate_of_change=0.07,
            product_min_temp=0.0,
            product_max_temp=4.0,
            compressor_load_pct=95.0
        )
        custom_eval = predictions.evaluate_custom_telemetry(payload=custom_payload, current_user=admin_user)
        assert custom_eval["excursion_probability"] > 0.5
        print(f"[TEST 6 PASSED] Custom ML Eval -> High Risk Verified ({custom_eval['excursion_probability']*100:.1f}%), Top SHAP: {list(custom_eval['shap_factors'].keys())[:3]}")

        # 7. Test Predictive Rescue Intelligence (Unique Feature 1)
        rescue_plan = rescue.get_rescue_options_for_shipment(shipment_id=s1.id, db=db, current_user=admin_user)
        assert len(rescue_plan["options"]) == 4
        print(f"[TEST 7 PASSED] Rescue Plan -> Recommended: {rescue_plan['recommended_action']} ({rescue_plan['recommended_priority']})")
        print(f"   Rationale: {rescue_plan['rationale']}")
        for opt in rescue_plan["options"]:
            print(f"     * {opt['title']} -> Cost: ${opt['estimated_cost_usd']}, Risk Reduction: {opt['spoilage_risk_reduction_pct']}%, Feasibility: {opt['feasibility']}")

        # 8. Test Human Approval Workflow
        recs = rescue.list_rescue_recommendations(status_filter="PROPOSED", db=db, current_user=admin_user)
        if recs:
            rec_id = recs[0].id
            approval = rescue.approve_rescue_recommendation(recommendation_id=rec_id, db=db, current_user=admin_user)
            assert approval["shipment_status"] == "REROUTED"
            print(f"[TEST 8 PASSED] Human Rescue Approval -> {approval['message']}")
            print(f"   Shipment status: {approval['shipment_status']} -> Assigned to: {approval['assigned_facility']}")

        # 9. Test Facilities
        facs = facilities.list_facilities(db=db, current_user=admin_user)
        assert len(facs) == 6
        print(f"[TEST 9 PASSED] Facilities -> Found {len(facs)} corridor facilities along Bengaluru-Mysuru.")

        # 10. Test Alerts
        alerts_list = alerts.list_alerts(is_acknowledged=None, severity=None, shipment_id=None, db=db, current_user=admin_user)
        assert len(alerts_list) >= 1
        a1 = alerts_list[0]
        ack = alerts.acknowledge_alert(alert_id=a1.id, db=db, current_user=admin_user)
        assert ack.is_acknowledged is True
        print(f"[TEST 10 PASSED] Alerts -> Acknowledged Alert #{a1.id} ({a1.alert_type} on shipment #{a1.shipment_id})")

        # 11. Test Simulator Tick
        sim_res = simulator.trigger_simulator_tick(current_user=admin_user)
        assert sim_res["status"] == "success"
        print(f"[TEST 11 PASSED] Telemetry Simulator -> Tick #{sim_res['tick_count']} processed {sim_res['processed_shipments']} shipments.")

        print("\n" + "="*70)
        print("ALL 11 BACKEND MODULE AND FEATURE TEST SUITES PASSED FLAWLESSLY!")
        print("="*70)

    finally:
        db.close()

if __name__ == "__main__":
    run_direct_tests()
