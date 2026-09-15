"""
AutoML API Routes
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.services import automl_service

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
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{run_id}")
async def get_automl_result(run_id: str, db: Session = Depends(get_db)):
    result = automl_service.get_automl_result(db, run_id)
    if not result:
        raise HTTPException(status_code=404, detail="AutoML run not found")
    return result
