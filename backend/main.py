from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from backend.config import settings
from backend.database import engine, Base
from database.seed import seed_database
from ml.predictor import get_predictor

# Import all routers
from backend.routers import (
    auth, shipments, telemetry, predictions, rescue, facilities, alerts, simulator, dashboard
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure tables exist, seed demo database, warm up ML models & SHAP explainer
    print("ColdGuard AI Backend starting up...")
    Base.metadata.create_all(bind=engine)
    try:
        seed_database()
    except Exception as e:
        print(f"Database seed note: {e}")

    try:
        # Warm up predictor
        get_predictor()
        print("ML Predictor & SHAP Explainer warmed up cleanly.")
    except Exception as e:
        print(f"Predictor warmup note: {e}")

    yield

    # Shutdown
    print("ColdGuard AI Backend shutting down...")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Uncertainty-Aware Predictive Cold Chain Monitoring and Rescue Intelligence System",
    lifespan=lifespan
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(shipments.router)
app.include_router(telemetry.router)
app.include_router(predictions.router)
app.include_router(rescue.router)
app.include_router(facilities.router)
app.include_router(alerts.router)
app.include_router(simulator.router)

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "database": settings.DATABASE_URL.split("://")[0]
    }

@app.get("/")
def root():
    return {
        "message": "Welcome to ColdGuard AI API. Visit /docs for the interactive Swagger documentation.",
        "health": "/api/health"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
    from io import BytesIO
from fastapi import UploadFile, File, HTTPException
import pandas as pd
from ml.feature_builder import prepare_external_dataframe

@app.post("/api/data/upload")
async def upload_custom_dataset(file: UploadFile = File(...)):
    contents = await file.read()
    filename = file.filename.lower()

    try:
        if filename.endswith(".csv"):
            raw_df = pd.read_csv(BytesIO(contents))
        elif filename.endswith((".xlsx", ".xls")):
            raw_df = pd.read_excel(BytesIO(contents))
        else:
            raise HTTPException(status_code=400, detail="Only .csv or .xlsx files are supported.")

        features_df = prepare_external_dataframe(raw_df)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    # Run batch predictions using your loaded ColdGuardPredictor instance
    results = []
    for idx, row in features_df.iterrows():
        pred = predictor.predict(row.to_dict())
        results.append({
            "row": int(idx) + 1,
            "current_temp": float(row["current_temp"]),
            "current_humidity": float(row["current_humidity"]),
            **pred,
        })

    return {
        "filename": file.filename,
        "total_rows": len(results),
        "predictions": results,
    }
