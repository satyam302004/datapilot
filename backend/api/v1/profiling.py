"""
DataPilot AI — Profiling API Routes
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.services import profiling_service
from backend.services import dataset_service
from backend.stores import datasets

router = APIRouter()


@router.post("/dataset/{dataset_id}")
async def profile_dataset(dataset_id: str, db: Session = Depends(get_db)):
    """Run profiling on an uploaded dataset."""
    if dataset_id not in datasets:
        ds = dataset_service.get_dataset_db(db, dataset_id)
        if not ds:
            raise HTTPException(status_code=404, detail="Dataset not found")

    df = datasets[dataset_id]["df"]
    result = profiling_service.profile_dataset(df)
    result["dataset_id"] = dataset_id
    result["name"] = datasets[dataset_id].get("name", "")
    return result
