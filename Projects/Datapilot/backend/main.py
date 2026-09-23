"""
DataPilot AI — FastAPI Application
Refactored to use modular routers while preserving all existing behavior.
"""

# Load environment variables first
from dotenv import load_dotenv
load_dotenv()

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.api.v1.router import v1_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app):
    """Startup/shutdown lifecycle — replaces deprecated on_event."""
    # --- startup ---
    try:
        from backend.db.session import engine, Base
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables ensured.")
    except Exception as e:
        logger.error(f"Failed to create tables: {e}")
    yield
    # --- shutdown ---


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount v1 API routes at /api (preserves existing paths)
# The router is organized under api/v1/ but mounted at /api for backward compatibility
app.include_router(v1_router, prefix="/api")

# Serve static frontend files
FRONTEND_DIR = settings.FRONTEND_DIR
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/", response_class=FileResponse)
async def serve_app():
    """Serve the main SPA"""
    index_path = FRONTEND_DIR / "index.html"
    return FileResponse(str(index_path))


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
