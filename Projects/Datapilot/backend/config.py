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
    # Bind to loopback by default — set HOST=0.0.0.0 explicitly in .env
    # for an actual network-facing deployment, not as a committed default.
    HOST: str = "127.0.0.1"
    PORT: int = 8000

    # CORS (comma-separated origins; use "*" for dev only)
    CORS_ORIGINS: str = "http://localhost:8000,http://127.0.0.1:8000"

    # Database
    DATABASE_URL: str = "postgresql+psycopg2://datapilot:datapilot@localhost:5432/datapilot"

    # AI / LLM
    GROQ_API_KEY: str = ""
    OLLAMA_BASE_URL: str = "http://localhost:11434/api/generate"
    OLLAMA_MODEL: str = "gemma3:4b-it-q4_K_M"

    # RAG / Vector Store
    CHROMA_PERSIST_DIR: str = ""
    RAG_TOP_K: int = 5
    COPILOT_HISTORY_LIMIT: int = 10
    DOCUMENT_STORAGE_DIR: str = ""
    MAX_DOCUMENT_SIZE_MB: int = 10

    # Dataset uploads
    MAX_UPLOAD_SIZE_MB: int = 50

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
settings.STORAGE_DIR.mkdir(exist_ok=True)
