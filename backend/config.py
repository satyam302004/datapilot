"""
DataPilot AI — Centralized Configuration
Uses pydantic-settings for environment variable management.
"""

from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # App
    APP_NAME: str = "DataPilot AI"
    APP_VERSION: str = "3.0.0"
    DEBUG: bool = False

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # CORS
    CORS_ORIGINS: str = "*"

    # Database
    DATABASE_URL: str = "postgresql+psycopg2://datapilot:datapilot@localhost:5432/datapilot"

    # AI / LLM
    GROQ_API_KEY: str = ""

    # Paths
    BASE_DIR: Path = Path(__file__).parent.parent
    FRONTEND_DIR: Path = Path(__file__).parent.parent / "frontend"
    UPLOAD_DIR: Path = Path(__file__).parent.parent / "uploads"
    SAMPLE_DATA_DIR: Path = Path(__file__).parent.parent / "sample_data"
    STORAGE_DIR: Path = Path(__file__).parent.parent / "storage"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()

# Ensure directories exist
settings.UPLOAD_DIR.mkdir(exist_ok=True)
settings.SAMPLE_DATA_DIR.mkdir(exist_ok=True)
