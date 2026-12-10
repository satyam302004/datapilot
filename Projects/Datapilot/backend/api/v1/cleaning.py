"""
DataPilot AI — Cleaning API Routes
"""

import logging

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.services import cleaning_service
from backend.stores import datasets

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/dataset/{dataset_id}")
async def clean_dataset(dataset_id: str, config: dict, db: Session = Depends(get_db)):
    """Apply cleaning operations to a dataset. Creates a new cleaned dataset."""
    if dataset_id not in datasets:
        raise HTTPException(status_code=404, detail="Dataset not found")

    operations = config.get("operations", [])
    if not operations:
        raise HTTPException(status_code=400, detail="No operations provided")

    try:
        result = cleaning_service.clean_dataset(db, dataset_id, operations)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception:
        logger.exception("Dataset cleaning failed for dataset_id=%s", dataset_id)
        raise HTTPException(status_code=500, detail="An internal error occurred. Please try again or contact support if the issue persists.")
