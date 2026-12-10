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
from backend.core.middleware import MaxBodySizeMiddleware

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

# Request-size guard (added before CORS so CORS stays outermost and its
# headers still attach to a 413 response — Starlette/FastAPI middleware
# execution order is the reverse of add_middleware call order).
app.add_middleware(
    MaxBodySizeMiddleware,
    max_bytes=(settings.MAX_UPLOAD_SIZE_MB + 10) * 1024 * 1024,
)

# CORS middleware
_cors_origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
_cors_wildcard = "*" in _cors_origins
if _cors_wildcard:
    logger.warning("CORS_ORIGINS includes '*' — disabling allow_credentials (browsers reject the combination anyway).")
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=not _cors_wildcard,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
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
