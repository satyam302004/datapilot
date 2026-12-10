"""
DataPilot AI — Pipeline API Routes
"""

import logging

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.services import dataset_service
from backend.stores import datasets, data_processor

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/execute")
async def execute_pipeline(config: dict, db: Session = Depends(get_db)):
    """Execute a complete preprocessing pipeline"""
    try:
        dataset_id = config.get("dataset_id")
        df = dataset_service.get_df(db, dataset_id)
        if df is None:
            raise HTTPException(status_code=404, detail="Dataset not found")
        df = df.copy()
        steps = config.get("steps", [])

        for step in steps:
            df = data_processor.apply_transform(df, step)

        # Register transformed dataset (DB + in-memory)
        import uuid
        new_id = uuid.uuid4().hex[:12]
        parent_name = datasets[dataset_id].get("name", "dataset")
        result = dataset_service.register_dataset(
            db=db,
            dataset_id=new_id,
            name=f"{parent_name} (transformed)",
            df=df,
        )

        return {
            "dataset_id": new_id,
            "stats": result["stats"],
            "rows": len(df),
            "columns": len(df.columns),
            "message": "Pipeline executed successfully!",
        }
    except HTTPException:
        raise
    except Exception:
        logger.exception("Pipeline execution failed")
        raise HTTPException(status_code=500, detail="An internal error occurred. Please try again or contact support if the issue persists.")
