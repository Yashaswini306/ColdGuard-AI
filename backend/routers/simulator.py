from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from typing import Dict, Any, List

from backend.services.simulator import simulator_engine
from backend.auth import get_current_user
from backend.models import User

router = APIRouter(prefix="/api/simulator", tags=["Live Corridor Telemetry Simulator"])

class FaultInjectionPayload(BaseModel):
    tracking_code: str
    fault_type: str  # TEMP_CREEP | SENSOR_FREEZE | DOOR_OPEN | SPIKE

@router.post("/tick")
def trigger_simulator_tick(current_user: User = Depends(get_current_user)):
    """
    Manually advances active shipments along the Bengaluru -> Mysuru corridor by one step.
    Computes live ML inference, SHAP explanations, DPCB condition budgets, and sensor trust.
    """
    results = simulator_engine.run_tick()
    return {
        "status": "success",
        "tick_count": simulator_engine.tick_counter,
        "processed_shipments": len(results),
        "results": results
    }

@router.post("/start")
def start_simulator_background(
    interval_seconds: int = Query(15, ge=5, le=60),
    current_user: User = Depends(get_current_user)
):
    if simulator_engine.is_running:
        return {"message": "Simulator is already actively running in background", "is_running": True}
    simulator_engine.start(interval_seconds=interval_seconds)
    return {
        "message": f"Background simulator started with {interval_seconds}s tick interval.",
        "is_running": True
    }

@router.post("/stop")
def stop_simulator_background(current_user: User = Depends(get_current_user)):
    simulator_engine.stop()
    return {"message": "Background simulator stopped.", "is_running": False}

@router.get("/status")
def get_simulator_status(current_user: User = Depends(get_current_user)):
    return {
        "is_running": simulator_engine.is_running,
        "total_ticks": simulator_engine.tick_counter,
        "active_fault_injections": simulator_engine.fault_injections
    }

@router.post("/fault")
def inject_corridor_fault(
    payload: FaultInjectionPayload,
    current_user: User = Depends(get_current_user)
):
    valid_faults = ["TEMP_CREEP", "SENSOR_FREEZE", "DOOR_OPEN", "SPIKE"]
    if payload.fault_type not in valid_faults:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid fault_type. Allowed types: {valid_faults}"
        )

    simulator_engine.inject_fault(payload.tracking_code, payload.fault_type)
    return {
        "message": f"Injected fault '{payload.fault_type}' into shipment '{payload.tracking_code}'.",
        "active_faults": simulator_engine.fault_injections
    }

@router.delete("/fault/{tracking_code}")
def clear_corridor_fault(
    tracking_code: str,
    current_user: User = Depends(get_current_user)
):
    simulator_engine.clear_fault(tracking_code)
    return {
        "message": f"Cleared faults for '{tracking_code}'.",
        "active_faults": simulator_engine.fault_injections
    }
