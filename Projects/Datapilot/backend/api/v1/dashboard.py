"""
DataPilot AI — Dashboard API Routes
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.services import dataset_service, experiment_service
from backend.stores import trained_models

router = APIRouter()


@router.get("/stats")
async def get_dashboard_stats(db: Session = Depends(get_db)):
    """Get dashboard overview stats"""
    all_experiments = experiment_service.list_experiments(db)

    best_acc = experiment_service.best_accuracy(db)

    return {
        "total_datasets": dataset_service.list_datasets_db(db).__len__(),
        "total_experiments": experiment_service.count_experiments(db),
        "total_models": len(trained_models),
        "best_accuracy": round(best_acc, 4),
        "recent_experiments": all_experiments[:5],
    }
