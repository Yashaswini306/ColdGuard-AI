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
