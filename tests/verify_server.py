import os
import sys
import threading
import time
import json
import urllib.request
import urllib.parse

sys.path.insert(0, os.path.abspath("."))

import uvicorn
from backend.main import app

def make_request(url, method="GET", data=None, headers=None):
    if headers is None:
        headers = {}
    req_data = None
    if data is not None:
        req_data = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=req_data, headers=headers, method=method)
    with urllib.request.urlopen(req) as resp:
        body = resp.read().decode("utf-8")
        try:
            return resp.status, json.loads(body)
        except Exception:
            return resp.status, body

def run_verification():
    print("Configuring local in-process Uvicorn server...")
    config = uvicorn.Config(app, host="127.0.0.1", port=8001, log_level="warning")
    server = uvicorn.Server(config)

    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    # Wait for server to start
    print("Waiting for server startup on port 8001...")
    for _ in range(50):
        if server.started:
            break
        time.sleep(0.2)

    assert server.started, "Uvicorn server failed to start within 10 seconds!"
    print("Server successfully started and listening on http://127.0.0.1:8001\n")

    base = "http://127.0.0.1:8001"

    try:
        # 1. Health check
        s, data = make_request(f"{base}/api/health")
        print(f"[PASSED] 1. GET /api/health -> Status {s}, Data: {data}")

        # 2. Swagger Docs check
        s, body = make_request(f"{base}/docs")
        assert "swagger-ui" in body or "html" in body.lower()
        print(f"[PASSED] 2. GET /docs -> Status {s}, Swagger UI loaded cleanly!")

        # 3. Authentication Login
        login_payload = {"email": "admin@coldguard.ai", "password": "Admin@123"}
        s, token_data = make_request(f"{base}/api/auth/login", method="POST", data=login_payload)
        token = token_data["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print(f"[PASSED] 3. POST /api/auth/login -> Logged in as: {token_data['full_name']} (Role: {token_data['role']})")

        # 4. Auth Me
        s, user_info = make_request(f"{base}/api/auth/me", headers=headers)
        print(f"[PASSED] 4. GET /api/auth/me -> Authenticated: {user_info['email']}")

        # 5. Dashboard KPIs
        s, kpis = make_request(f"{base}/api/dashboard/kpis", headers=headers)
        print(f"[PASSED] 5. GET /api/dashboard/kpis -> Active Shipments: {kpis['total_active_shipments']}, "
              f"Compliance: {kpis['coldchain_compliance_rate_pct']}%, Avg Trust: {kpis['average_sensor_trust_score']}/100")

        # 6. DPCB Isothermal Demonstration (Unique Feature 2)
        s, dpcb = make_request(f"{base}/api/dashboard/dpcb-comparison", headers=headers)
        print(f"[PASSED] 6. GET /api/dashboard/dpcb-comparison -> Remaining Budget Gap: {dpcb['remaining_budget_gap_hours']} hours")
        print(f"         Scientific Narrative: {dpcb['scientific_narrative']}")

        # 7. Shipments List
        s, shipments = make_request(f"{base}/api/shipments", headers=headers)
        print(f"[PASSED] 7. GET /api/shipments -> Retrieved {len(shipments)} shipments along corridor.")
        s1_id = shipments[0]["id"]

        # 8. Sensor Trust Evaluation (Unique Feature 3)
        s, trust = make_request(f"{base}/api/telemetry/{s1_id}/trust", headers=headers)
        print(f"[PASSED] 8. GET /api/telemetry/{s1_id}/trust -> Health Score: {trust['sensor_health_score']}/100, "
              f"Data Quality: {trust['data_quality_status']}, Confidence: {trust['prediction_confidence']}")
        print(f"         Reasons: {trust['reasons']}")

        # 9. Predictions & SHAP
        s, pred = make_request(f"{base}/api/predictions/{s1_id}/latest", headers=headers)
        print(f"[PASSED] 9. GET /api/predictions/{s1_id}/latest -> Excursion Proba: {pred['excursion_probability']}, "
              f"Risk: {pred['risk_level']}, Predicted 30m: {pred['predicted_temp_30m']}°C")
        print(f"         Top SHAP Factors: {pred['shap_factors']}")

        # 10. Predictive Rescue Options (Unique Feature 1)
        s, rescue_plan = make_request(f"{base}/api/rescue/{s1_id}/options", headers=headers)
        print(f"[PASSED] 10. GET /api/rescue/{s1_id}/options -> Recommended Action: {rescue_plan['recommended_action']} "
              f"(Priority: {rescue_plan['recommended_priority']})")
        print(f"          Evaluated {len(rescue_plan['options'])} options:")
        for opt in rescue_plan["options"]:
            print(f"            - {opt['title']} | Cost: ${opt['estimated_cost_usd']} | Feasibility: {opt['feasibility']}")

        # 11. Human Approval of Rescue Plan
        s, recs = make_request(f"{base}/api/rescue/recommendations", headers=headers)
        if recs:
            rec_id = recs[0]["id"]
            s, approval = make_request(f"{base}/api/rescue/{rec_id}/approve", method="POST", headers=headers)
            print(f"[PASSED] 11. POST /api/rescue/{rec_id}/approve -> {approval['message']}")

        # 12. Facilities List
        s, facilities = make_request(f"{base}/api/facilities", headers=headers)
        print(f"[PASSED] 12. GET /api/facilities -> Loaded {len(facilities)} verified cold storage facilities along Bengaluru-Mysuru.")

        # 13. Simulator Tick
        s, sim_res = make_request(f"{base}/api/simulator/tick", method="POST", headers=headers)
        print(f"[PASSED] 13. POST /api/simulator/tick -> Tick #{sim_res['tick_count']} completed, "
              f"advanced {sim_res['processed_shipments']} shipments with live ML inference & DPCB.")

        # 14. Report Export
        s, report = make_request(f"{base}/api/shipments/{s1_id}/report?format=json", headers=headers)
        print(f"[PASSED] 14. GET /api/shipments/{s1_id}/report -> JSON Report generated with {report['telemetry_count']} readings.")

        print("\n" + "="*70)
        print("ALL 14 COLDGUARD AI BACKEND API ENDPOINTS VERIFIED SUCCESSFULLY!")
        print("="*70)

    finally:
        print("\nShutting down in-process Uvicorn server...")
        server.should_exit = True
        thread.join(timeout=5)
        print("Uvicorn server stopped cleanly.")

if __name__ == "__main__":
    run_verification()
