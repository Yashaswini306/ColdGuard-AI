import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    PROJECT_NAME: str = "ColdGuard AI"
    VERSION: str = "1.0.0"
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./coldguard.db")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "coldguard_super_secret_jwt_key_change_in_production_2026_xyz")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))
    ML_ARTIFACTS_DIR: str = os.getenv("ML_ARTIFACTS_DIR", "ml/artifacts")
    DATA_DIR: str = os.getenv("DATA_DIR", "ml/data")

    class Config:
        env_file = ".env"
        extra = "allow"

settings = Settings()
