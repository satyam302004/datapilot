"""
AutoML API Routes
"""

import logging

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.services import automl_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/run")
async def run_automl(config: dict, db: Session = Depends(get_db)):
    try:
        dataset_id = config.get("dataset_id")
        if not dataset_id:
            raise HTTPException(status_code=400, detail="dataset_id is required")

        result = automl_service.run_automl(
            db=db,
            dataset_id=dataset_id,
            target_column=config.get("target_column"),
            problem_type=config.get("problem_type"),
            primary_metric=config.get("primary_metric"),
            test_size=config.get("test_size", 0.2),
            auto_tune=config.get("auto_tune", False),
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception:
        logger.exception("AutoML run failed")
        raise HTTPException(status_code=500, detail="An internal error occurred. Please try again or contact support if the issue persists.")


@router.get("/{run_id}")
async def get_automl_result(run_id: str, db: Session = Depends(get_db)):
    result = automl_service.get_automl_result(db, run_id)
    if not result:
        raise HTTPException(status_code=404, detail="AutoML run not found")
    return result
