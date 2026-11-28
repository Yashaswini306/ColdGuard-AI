import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, Any

from backend.database import get_db
from backend.models import Shipment, Prediction, User
from backend.schemas import PredictionResponse, MLInferencePayload
from ml.predictor import get_predictor
from backend.auth import get_current_user

router = APIRouter(prefix="/api/predictions", tags=["Predictions & SHAP"])

@router.get("/{shipment_id}/latest")
def get_latest_prediction_with_shap(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    pred = (
        db.query(Prediction)
        .filter(Prediction.shipment_id == shipment_id)
        .order_by(Prediction.timestamp.desc())
        .first()
    )
    if not pred:
        raise HTTPException(status_code=404, detail="No predictions available for this shipment")

    shap_data = {}
    if pred.shap_factors_json:
        try:
            shap_data = json.loads(pred.shap_factors_json)
        except Exception:
            shap_data = {}

    return {
        "id": pred.id,
        "shipment_id": pred.shipment_id,
        "timestamp": pred.timestamp.isoformat(),
        "excursion_probability": pred.excursion_probability,
        "predicted_temp_30m": pred.predicted_temp_30m,
        "minutes_to_threshold": pred.minutes_to_threshold,
        "risk_level": pred.risk_level,
        "confidence_level": pred.confidence_level,
        "uncertainty_reason": pred.uncertainty_reason,
        "shap_factors": shap_data
    }

@router.post("/evaluate")
def evaluate_custom_telemetry(
    payload: MLInferencePayload,
    current_user: User = Depends(get_current_user)
):
    predictor = get_predictor()
    res = predictor.predict(payload.dict())
    return res
