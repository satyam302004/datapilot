"""
DataPilot AI — Dashboard API Routes
Handles dashboard statistics.
"""

from fastapi import APIRouter

from backend.stores import datasets, trained_models, experiment_tracker

router = APIRouter()


@router.get("/stats")
async def get_dashboard_stats():
    """Get dashboard overview stats"""
    all_experiments = experiment_tracker.get_all_experiments()

    best_accuracy = 0
    if all_experiments:
        for exp in all_experiments:
            acc = exp.get("metrics", {}).get("accuracy", 0)
            if acc > best_accuracy:
                best_accuracy = acc

    return {
        "total_datasets": len(datasets),
        "total_experiments": len(all_experiments),
        "total_models": len(trained_models),
        "best_accuracy": round(best_accuracy, 4),
        "recent_experiments": all_experiments[-5:] if all_experiments else []
    }
