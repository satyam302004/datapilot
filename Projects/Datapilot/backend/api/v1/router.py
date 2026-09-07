"""
DataPilot AI — v1 API Router
Aggregates all v1 sub-routers.
"""

from fastapi import APIRouter

from backend.api.v1.datasets import router as datasets_router
from backend.api.v1.models import router as models_router
from backend.api.v1.experiments import router as experiments_router
from backend.api.v1.pipeline import router as pipeline_router
from backend.api.v1.copilot import router as copilot_router
from backend.api.v1.dashboard import router as dashboard_router

v1_router = APIRouter()

v1_router.include_router(datasets_router, prefix="/data", tags=["datasets"])
v1_router.include_router(models_router, prefix="/models", tags=["models"])
v1_router.include_router(experiments_router, prefix="/experiments", tags=["experiments"])
v1_router.include_router(pipeline_router, prefix="/pipeline", tags=["pipeline"])
v1_router.include_router(copilot_router, prefix="/copilot", tags=["copilot"])
v1_router.include_router(dashboard_router, prefix="/dashboard", tags=["dashboard"])
