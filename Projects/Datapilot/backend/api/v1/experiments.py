"""
DataPilot AI — Experiment Tracking API Routes
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.services import experiment_service

router = APIRouter()


@router.get("")
async def list_experiments(db: Session = Depends(get_db)):
    """List all experiments"""
    return {"experiments": experiment_service.list_experiments(db)}


@router.get("/{experiment_id}")
async def get_experiment(experiment_id: str, db: Session = Depends(get_db)):
    """Get details of a specific experiment"""
    exp = experiment_service.get_experiment(db, experiment_id)
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return exp


@router.delete("/{experiment_id}")
async def delete_experiment(experiment_id: str, db: Session = Depends(get_db)):
    """Delete an experiment"""
    success = experiment_service.delete_experiment(db, experiment_id)
    if not success:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return {"message": "Experiment deleted"}
