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
from backend.api.v1.validation import router as validation_router
from backend.api.v1.quality import router as quality_router
from backend.api.v1.cleaning import router as cleaning_router
from backend.api.v1.profiling import router as profiling_router
from backend.api.v1.eda import router as eda_router
from backend.api.v1.automl import router as automl_router
from backend.api.v1.explainability import router as explainability_router
from backend.api.v1.decision_intelligence import router as decision_router
from backend.api.v1.business_dashboard import router as biz_dashboard_router
from backend.api.v1.reports import router as reports_router

v1_router = APIRouter()

v1_router.include_router(datasets_router, prefix="/data", tags=["datasets"])
v1_router.include_router(models_router, prefix="/models", tags=["models"])
v1_router.include_router(experiments_router, prefix="/experiments", tags=["experiments"])
v1_router.include_router(pipeline_router, prefix="/pipeline", tags=["pipeline"])
v1_router.include_router(copilot_router, prefix="/copilot", tags=["copilot"])
v1_router.include_router(dashboard_router, prefix="/dashboard", tags=["dashboard"])
v1_router.include_router(validation_router, prefix="/validation", tags=["validation"])
v1_router.include_router(quality_router, prefix="/quality", tags=["quality"])
v1_router.include_router(cleaning_router, prefix="/cleaning", tags=["cleaning"])
v1_router.include_router(profiling_router, prefix="/profiling", tags=["profiling"])
v1_router.include_router(eda_router, prefix="/eda", tags=["eda"])
v1_router.include_router(automl_router, prefix="/automl", tags=["automl"])
v1_router.include_router(explainability_router, prefix="/explainability", tags=["explainability"])
v1_router.include_router(decision_router, prefix="/decision-intelligence", tags=["decision-intelligence"])
v1_router.include_router(biz_dashboard_router, prefix="/business-dashboard", tags=["business-dashboard"])
v1_router.include_router(reports_router, prefix="/reports", tags=["reports"])
