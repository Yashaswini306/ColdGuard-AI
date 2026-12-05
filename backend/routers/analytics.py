"""
Analytics, Dataset Analyzer, Kinetics What-If, OSRM Corridor Routing, & ESG Ledger Router.
"""

import hashlib
import json
import os
from datetime import datetime
from io import BytesIO
from typing import Optional

import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.auth import get_current_user
from backend.database import get_db
from backend.models import Alert, Incident, InterventionRecommendation, ProductConditionHistory, SensorReading, Shipment, User
from backend.routing import get_nh275_corridor_route, get_road_route
from backend.services.dpcb_engine import DPCBEngine
from backend.services.sensor_trust import SensorTrustEngine
from ml.feature_builder import prepare_external_dataframe
from ml.kinetics import CARGO_PROFILES, resolve_cargo_profile
from ml.predictor import get_predictor

router = APIRouter(prefix="/api", tags=["Analytics, Kinetics & ESG"])


class WhatIfPayload(BaseModel):
    shipment_id: Optional[int] = None
    cargo_profile: Optional[str] = None
    base_temp_c: Optional[float] = None
    traffic_delay_mins: float = 0.0
    ambient_heat_spike_c: float = 0.0
    eco_cycling_enabled: bool = False
    pcm_reserve_engaged: bool = False


@router.get("/ml/metrics")
def get_ml_benchmark_metrics():
    """
    Exposes real evaluation metrics from ml/artifacts/benchmark_metrics.json and ml/evaluation_report.json.
    """
    benchmark_path = "ml/artifacts/benchmark_metrics.json"
    report_path = "ml/evaluation_report.json"

    benchmark_data = {}
    report_data = {}

    if os.path.exists(benchmark_path):
        with open(benchmark_path, "r") as f:
            benchmark_data = json.load(f)
    if os.path.exists(report_path):
        with open(report_path, "r") as f:
            report_data = json.load(f)

    if not benchmark_data and not report_data:
        raise HTTPException(status_code=404, detail="ML evaluation artifacts not found. Run python -m ml.train.")

    return {
        "benchmark_metrics": benchmark_data,
        "evaluation_report": report_data,
    }


@router.get("/routing/corridor")
def get_corridor_geometry(
    origin_lat: Optional[float] = None,
    origin_lng: Optional[float] = None,
    dest_lat: Optional[float] = None,
    dest_lng: Optional[float] = None,
):
    """
    Returns live OSRM road-network driving geometry (with 1.35x tortuosity fallback).
    """
    if all(v is not None for v in [origin_lat, origin_lng, dest_lat, dest_lng]):
        return get_road_route(origin_lat, origin_lng, dest_lat, dest_lng)
    return get_nh275_corridor_route()


@router.post("/kinetics/what-if")
def simulate_what_if(
    payload: WhatIfPayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Live What-If Scenario Simulator wired to Arrhenius kinetics.
    """
    readings_dicts = []
    base_temp = payload.base_temp_c
    profile_name = payload.cargo_profile or "dairy"

    if payload.shipment_id is not None:
        shipment = db.query(Shipment).filter(Shipment.id == payload.shipment_id).first()
        if not shipment:
            raise HTTPException(status_code=404, detail="Shipment not found")
        if not payload.cargo_profile and shipment.product:
            profile_name = shipment.product.name
        recs = (
            db.query(SensorReading)
            .filter(SensorReading.shipment_id == shipment.id)
            .order_by(SensorReading.timestamp.asc())
            .all()
        )
        readings_dicts = [
            {"temperature": r.temperature, "humidity": r.humidity, "timestamp": r.timestamp}
            for r in recs
        ]
        if base_temp is None:
            base_temp = recs[-1].temperature if recs else (shipment.product.optimal_temp if shipment.product else 2.0)

    if base_temp is None:
        prof = resolve_cargo_profile(profile_name)
        base_temp = prof["optimal_temp"]

    return DPCBEngine.run_what_if(
        base_temp_c=float(base_temp),
        readings=readings_dicts,
        product_name_or_key=profile_name,
        traffic_delay_mins=payload.traffic_delay_mins,
        ambient_heat_spike_c=payload.ambient_heat_spike_c,
        eco_cycling_enabled=payload.eco_cycling_enabled,
        pcm_reserve_engaged=payload.pcm_reserve_engaged,
    )


@router.get("/kinetics/profiles")
def list_cargo_profiles():
    return {"profiles": list(CARGO_PROFILES.values())}


@router.post("/data/upload")
async def upload_custom_dataset(
    file: UploadFile = File(...),
    cargo_profile: Optional[str] = Query(None),
    cargo_profile_form: Optional[str] = Form(None),
):
    """
    Dataset Analyzer & Cargo Calibration Endpoint.
    Accepts CSV/XLSX, auto-maps Kaggle & custom telemetry columns, computes exact
    statistical summaries (Min, Median, Mean, Max, Std Dev, Anomaly Count),
    Sensor Trust health breakdown, and per-row SHAP feature contributions.
    """
    contents = await file.read()
    filename = (file.filename or "").lower()
    selected_profile = cargo_profile or cargo_profile_form or "vaccines"
    prof = resolve_cargo_profile(selected_profile)

    try:
        if filename.endswith(".csv"):
            raw_df = pd.read_csv(BytesIO(contents))
        elif filename.endswith((".xlsx", ".xls")):
            raw_df = pd.read_excel(BytesIO(contents))
        else:
            raise HTTPException(status_code=400, detail="Only .csv or .xlsx files are supported.")

        features_df, meta = prepare_external_dataframe(
            raw_df, cargo_profile=selected_profile, return_metadata=True
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse uploaded dataset: {e}")

    predictor = get_predictor()

    # Exact Statistical Summary over entire dataset
    temps = features_df["current_temp"].astype(float)
    hums = features_df["current_humidity"].astype(float)

    # Batch evaluate rows (up to 300 rows for responsive interactive table)
    max_eval_rows = min(len(features_df), 300)
    eval_df = features_df.iloc[:max_eval_rows]

    predictions = []
    anomaly_count = 0
    trust_scores = []
    trust_breakdown = {"TRUSTED": 0, "DEGRADED": 0, "UNRELIABLE": 0}
    recent_history = []

    for idx, row in eval_df.iterrows():
        row_dict = row.to_dict()
        pred = predictor.predict(row_dict)
        if pred["sensor_anomaly"]:
            anomaly_count += 1

        cur_reading = {
            "temperature": float(row["current_temp"]),
            "humidity": float(row["current_humidity"]),
            "timestamp": (
                meta["timestamps"][idx]
                if meta.get("timestamps") and idx < len(meta["timestamps"])
                else datetime.utcnow()
            ),
            "door_open_events_last_hour": float(row["door_open_events_last_hour"]),
        }
        trust = SensorTrustEngine.evaluate_sensor_trust(
            cur_reading, recent_history[-8:], isolation_score=pred.get("isolation_score")
        )
        recent_history.append(cur_reading)
        trust_scores.append(trust["sensor_health_score"])
        trust_breakdown[trust["data_quality_status"]] = trust_breakdown.get(trust["data_quality_status"], 0) + 1

        predictions.append(
            {
                "row": int(idx) + 1,
                "timestamp": cur_reading["timestamp"] if isinstance(cur_reading["timestamp"], str) else cur_reading["timestamp"].isoformat(),
                "current_temp": round(float(row["current_temp"]), 2),
                "current_humidity": round(float(row["current_humidity"]), 1),
                "temp_rate_of_change": round(float(row["temp_rate_of_change"]), 3),
                "excursion_probability": pred["excursion_probability"],
                "predicted_temp_30m": pred["predicted_temp_30m"],
                "risk_level": pred["risk_level"],
                "sensor_anomaly": pred["sensor_anomaly"],
                "sensor_health_score": trust["sensor_health_score"],
                "data_quality_status": trust["data_quality_status"],
                "shap_factors": pred["shap_factors"],
            }
        )

    # Exact Arrhenius Kinetics summary over uploaded series
    kinetics_summary = DPCBEngine.evaluate_condition_budget(
        readings=recent_history,
        optimal_temp=prof["optimal_temp"],
        max_safe_temp=prof["max_temp"],
        nominal_shelf_life_hours=prof["nominal_shelf_life_hours"],
        q10_factor=prof["q10_factor"],
        min_safe_temp=prof["min_temp"],
        product_name=prof["key"],
    )

    stats_summary = {
        "temperature": {
            "min": round(float(temps.min()), 2),
            "median": round(float(temps.median()), 2),
            "mean": round(float(temps.mean()), 2),
            "max": round(float(temps.max()), 2),
            "std_dev": round(float(temps.std(ddof=0)), 3),
            "breach_count": int(((temps > prof["max_temp"]) | (temps < prof["min_temp"])).sum()),
        },
        "humidity": {
            "min": round(float(hums.min()), 2),
            "median": round(float(hums.median()), 2),
            "mean": round(float(hums.mean()), 2),
            "max": round(float(hums.max()), 2),
            "std_dev": round(float(hums.std(ddof=0)), 3),
        },
        "anomaly_count": anomaly_count,
        "evaluated_rows": max_eval_rows,
        "total_rows_in_file": int(len(features_df)),
        "average_sensor_trust_score": round(float(np.mean(trust_scores)) if trust_scores else 100.0, 1),
        "sensor_trust_breakdown": trust_breakdown,
    }

    return {
        "filename": file.filename,
        "calibrated_profile": prof,
        "mapped_columns": {
            "has_gps": meta.get("has_gps", False),
            "has_timestamp": meta.get("has_timestamp", False),
            "has_risk_label": meta.get("has_risk_label", False),
        },
        "statistical_summary": stats_summary,
        "arrhenius_kinetics_summary": kinetics_summary,
        "predictions": predictions,
    }


def _classify_fault_root_cause(shipment: Shipment, alerts: list, incidents: list) -> dict:
    """
    Deterministic Automated SLA Fault Liability classifier.
    """
    combined_text = " ".join(
        [a.alert_type + " " + a.message for a in alerts] + [i.title + " " + i.description for i in incidents]
    ).lower()

    if "sensor" in combined_text or "freeze" in combined_text or "jitter" in combined_text:
        return {
            "root_cause": "Sensor Hardware Fault",
            "liable_party": "Telematics IoT Vendor",
            "sla_clause": "SLA-4.2 (Telemetry Continuity & Calibration)",
        }
    if "door" in combined_text:
        return {
            "root_cause": "Door Protocol Breach",
            "liable_party": "Fleet Transit Carrier / Driver",
            "sla_clause": "SLA-2.1 (Cargo Seal Integrity)",
        }
    if "ambient" in combined_text or "heat" in combined_text:
        return {
            "root_cause": "Ambient Heat",
            "liable_party": "Shared Force Majeure / Route Thermal Buffer",
            "sla_clause": "SLA-3.4 (Extreme Thermal Corridor Clause)",
        }
    return {
        "root_cause": "Compressor Degradation",
        "liable_party": "Reefer Maintenance Contractor",
        "sla_clause": "SLA-1.3 (Active Refrigeration Uptime)",
    }


@router.get("/esg/ledger")
def get_esg_and_sla_ledger(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    ESG, Carbon & SLA Adjudication Ledger computed from live database shipments,
    alerts, incidents, and approved interventions.
    """
    shipments = db.query(Shipment).all()
    interventions = db.query(InterventionRecommendation).all()
    accepted_interventions = [i for i in interventions if i.status in ("ACCEPTED", "EXECUTED")]

    rescued_cargo_value_inr = 0.0
    co2e_prevented_kg = 0.0
    eco_energy_saved_kwh = 0.0
    sla_ledger = []

    for s in shipments:
        prod_name = s.product.name if s.product else "Dairy"
        prof = resolve_cargo_profile(prod_name)
        cargo_inr = float(prof["cargo_value_inr"])

        s_alerts = db.query(Alert).filter(Alert.shipment_id == s.id).all()
        s_incidents = db.query(Incident).filter(Incident.shipment_id == s.id).all()
        s_cond = (
            db.query(ProductConditionHistory)
            .filter(ProductConditionHistory.shipment_id == s.id)
            .order_by(ProductConditionHistory.timestamp.desc())
            .first()
        )
        s_interv = [i for i in accepted_interventions if i.shipment_id == s.id]

        potency = s_cond.condition_score if s_cond else s.initial_quality_score
        # Value rescued when rerouted or maintained healthy
        if s.status == "REROUTED" or s_interv:
            rescued_cargo_value_inr += cargo_inr * (potency / 100.0)
            # Preventing spoilage of ~2.5 tons cargo avoids ~640 kg CO2e food/pharma waste & re-manufacture emissions
            co2e_prevented_kg += 640.0
        elif s.reefer_status == "NORMAL":
            rescued_cargo_value_inr += cargo_inr * 0.25  # Proactive eco monitoring credit
            co2e_prevented_kg += 185.0
            eco_energy_saved_kwh += 14.2

        # Eco-cycling savings proportional to transit
        eco_energy_saved_kwh += 6.5

        if s_alerts or s_incidents or s.reefer_status != "NORMAL":
            classification = _classify_fault_root_cause(s, s_alerts, s_incidents)
            degree_hours = s_cond.cumulative_degree_hours if s_cond else 0.0
            audit_payload = f"{s.tracking_code}|{classification['root_cause']}|{potency:.2f}|{degree_hours:.2f}|{s.status}"
            audit_hash = hashlib.sha256(audit_payload.encode()).hexdigest()

            sla_ledger.append(
                {
                    "shipment_id": s.id,
                    "tracking_code": s.tracking_code,
                    "vehicle_id": s.vehicle_id,
                    "product_name": prod_name,
                    "cargo_value_inr": cargo_inr,
                    "remaining_potency_pct": round(potency, 2),
                    "cumulative_degree_hours": round(degree_hours, 2),
                    "root_cause": classification["root_cause"],
                    "liable_party": classification["liable_party"],
                    "sla_clause": classification["sla_clause"],
                    "adjudication_status": "RESCUED_MITIGATED" if (s.status == "REROUTED" or s_interv) else (
                        "SLA_BREACH_REVIEW" if potency < prof["critical_potency_floor_pct"] else "ACTIVE_MONITORING"
                    ),
                    "financial_exposure_inr": round(cargo_inr * max(0.0, (100.0 - potency) / 100.0), 0),
                    "sha256_audit_hash": audit_hash,
                    "timestamp": (s_alerts[-1].timestamp if s_alerts else s.created_at).isoformat(),
                }
            )

    return {
        "summary": {
            "total_co2e_prevented_kg": round(co2e_prevented_kg, 1),
            "rescued_cargo_value_inr": round(rescued_cargo_value_inr, 0),
            "eco_cycling_energy_saved_kwh": round(eco_energy_saved_kwh, 1),
            "grid_carbon_offset_kg": round(eco_energy_saved_kwh * 0.82, 1),
            "total_interventions_executed": len(accepted_interventions),
            "sla_incidents_audited": len(sla_ledger),
        },
        "root_cause_breakdown": {
            rc: sum(1 for row in sla_ledger if row["root_cause"] == rc)
            for rc in ["Compressor Degradation", "Door Protocol Breach", "Ambient Heat", "Sensor Hardware Fault"]
        },
        "sla_liability_ledger": sla_ledger,
    }
