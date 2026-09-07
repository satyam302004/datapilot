"""
DataPilot AI — Experiment Tracking API Routes
Handles experiment listing, retrieval, and deletion.
"""

from fastapi import APIRouter, HTTPException

from backend.stores import experiment_tracker

router = APIRouter()


@router.get("")
async def list_experiments():
    """List all experiments"""
    return {"experiments": experiment_tracker.get_all_experiments()}


@router.get("/{experiment_id}")
async def get_experiment(experiment_id: str):
    """Get details of a specific experiment"""
    exp = experiment_tracker.get_experiment(experiment_id)
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return exp


@router.delete("/{experiment_id}")
async def delete_experiment(experiment_id: str):
    """Delete an experiment"""
    success = experiment_tracker.delete_experiment(experiment_id)
    if not success:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return {"message": "Experiment deleted"}
