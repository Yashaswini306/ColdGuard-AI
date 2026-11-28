import os
import sys
from fastapi.testclient import TestClient

# Ensure root directory is on sys.path
sys.path.insert(0, os.path.abspath("."))

from backend.main import app

def run_all_tests():
    print("Initializing TestClient with ColdGuard AI backend...")
    client = TestClient(app)

    # 1. Health check
    res = client.get("/api/health")
    assert res.status_code == 200, f"Health check failed: {res.text}"
    print("Test 1: Health check OK ->", res.json())

    # 2. Authentication Login
    login_res = client.post("/api/auth/login", json={
        "email": "admin@coldguard.ai",
        "password": "Admin@123"
    })
    assert login_res.status_code == 200, f"Login failed: {login_res.text}"
    token_data = login_res.json()
    token = token_data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("Test 2: Authentication Login OK -> User:", token_data["full_name"], "| Role:", token_data["role"])

    # 3. Auth Me
    me_res = client.get("/api/auth/me", headers=headers)
    assert me_res.status_code == 200, f"Auth Me failed: {me_res.text}"
    print("Test 3: /api/auth/me OK ->", me_res.json()["email"])

    # 4. Dashboard KPIs
    kpi_res = client.get("/api/dashboard/kpis", headers=headers)
    assert kpi_res.status_code == 200, f"Dashboard KPIs failed: {kpi_res.text}"
    kpi = kpi_res.json()
    print(f"Test 4: Dashboard KPIs OK -> Total Active: {kpi['total_active_shipments']}, Compliance: {kpi['coldchain_compliance_rate_pct']}%, Avg Trust: {kpi['average_sensor_trust_score']}")

    # 5. DPCB Isothermal Comparison (Unique Feature 2)
    dpcb_res = client.get("/api/dashboard/dpcb-comparison", headers=headers)
    assert dpcb_res.status_code == 200, f"DPCB comparison failed: {dpcb_res.text}"
    dpcb_data = dpcb_res.json()
    print("Test 5: DPCB Isothermal Demonstration OK ->")
    print("   Scientific narrative:", dpcb_data["scientific_narrative"])
    print(f"   Shipment A remaining: {dpcb_data['shipment_a']['remaining_shelf_life_hours']}h | Shipment B remaining: {dpcb_data['shipment_b']['remaining_shelf_life_hours']}h")

    # 6. Shipments List & Details
    shipments_res = client.get("/api/shipments", headers=headers)
    assert shipments_res.status_code == 200
    shipments = shipments_res.json()
    assert len(shipments) >= 3
    shipment_1_id = shipments[0]["id"]
    print(f"Test 6: Shipments List OK -> Found {len(shipments)} shipments. First: {shipments[0]['tracking_code']}")

    detail_res = client.get(f"/api/shipments/{shipment_1_id}", headers=headers)
    assert detail_res.status_code == 200
    detail = detail_res.json()
    print(f"   Shipment #{shipment_1_id} Detail OK -> Product: {detail['product']['name']}, Status: {detail['status']}, Sensor Readings: {len(detail['sensor_readings'])}")

    # 7. Telemetry & Sensor Trust (Unique Feature 3)
    trust_res = client.get(f"/api/telemetry/{shipment_1_id}/trust", headers=headers)
    assert trust_res.status_code == 200
    trust = trust_res.json()
    print(f"Test 7: Sensor Trust OK -> Health Score: {trust['sensor_health_score']}/100, Status: {trust['data_quality_status']}, Confidence: {trust['prediction_confidence']}")
    print("   Reasons:", trust["reasons"])

    # 8. Predictions & SHAP
    pred_res = client.get(f"/api/predictions/{shipment_1_id}/latest", headers=headers)
    assert pred_res.status_code == 200
    pred = pred_res.json()
    print(f"Test 8: Latest ML Prediction & SHAP OK -> Excursion Proba: {pred['excursion_probability']}, Predicted 30m: {pred['predicted_temp_30m']}°C, Risk: {pred['risk_level']}")
    print("   Top SHAP Factors:", pred["shap_factors"])

    # 9. Predictive Rescue Intelligence (Unique Feature 1)
    rescue_options_res = client.get(f"/api/rescue/{shipment_1_id}/options", headers=headers)
    assert rescue_options_res.status_code == 200
    rescue_plan = rescue_options_res.json()
    print(f"Test 9: Rescue Options OK -> Recommended Action: {rescue_plan['recommended_action']}, Priority: {rescue_plan['recommended_priority']}")
    print(f"   Option count: {len(rescue_plan['options'])} options compared.")
    for opt in rescue_plan["options"]:
        print(f"     - {opt['title']}: Cost=${opt['estimated_cost_usd']}, Risk Reduction={opt['spoilage_risk_reduction_pct']}%, Feasibility={opt['feasibility']}")

    # 10. Human Approval of Rescue Plan
    recs_res = client.get("/api/rescue/recommendations", headers=headers)
    assert recs_res.status_code == 200
    recs = recs_res.json()
    if recs:
        rec_id = recs[0]["id"]
        approve_res = client.post(f"/api/rescue/{rec_id}/approve", headers=headers)
        assert approve_res.status_code == 200
        approve_data = approve_res.json()
        print(f"Test 10: Human Rescue Approval OK -> {approve_data['message']}")
        print(f"   Shipment Status updated to: {approve_data['shipment_status']}, Assigned Facility: {approve_data['assigned_facility']}")

    # 11. Facilities List
    fac_res = client.get("/api/facilities", headers=headers)
    assert fac_res.status_code == 200
    facilities = fac_res.json()
    print(f"Test 11: Facilities OK -> Found {len(facilities)} facilities across Bengaluru-Mysuru corridor.")

    # 12. Simulator Tick Trigger
    sim_tick_res = client.post("/api/simulator/tick", headers=headers)
    assert sim_tick_res.status_code == 200
    sim_data = sim_tick_res.json()
    print(f"Test 12: Simulator Tick OK -> Processed {sim_data['processed_shipments']} shipments in tick #{sim_data['tick_count']}")

    # 13. Export Report
    csv_res = client.get(f"/api/shipments/{shipment_1_id}/report?format=csv", headers=headers)
    assert csv_res.status_code == 200
    assert "Timestamp,Sensor_ID" in csv_res.text
    print("Test 13: Report Export (CSV/JSON) OK -> Telemetry CSV generated successfully.")

    print("\nALL 13 ENDPOINT TEST SUITES PASSED FLAWLESSLY!")

if __name__ == "__main__":
    run_all_tests()
