"""
Explainability API Routes
"""

import logging

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.services import xai_service
from backend.core.serialization import json_safe

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/{model_id}/global")
async def global_explanation(model_id: str, config: dict, db: Session = Depends(get_db)):
    try:
        dataset_id = config.get("dataset_id")
        if not dataset_id:
            raise HTTPException(status_code=400, detail="dataset_id is required")

        result = xai_service.global_explanation(db, dataset_id, model_id)
        if result["status"] in ("unsupported", "unavailable", "error"):
            raise HTTPException(status_code=400, detail=result.get("reason", "Explanation not available"))
        return json_safe(result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except HTTPException:
        raise
    except Exception:
        logger.exception("Explainability request failed")
        raise HTTPException(status_code=500, detail="An internal error occurred. Please try again or contact support if the issue persists.")


@router.post("/{model_id}/local")
async def local_explanation(model_id: str, config: dict, db: Session = Depends(get_db)):
    try:
        dataset_id = config.get("dataset_id")
        sample_index = config.get("sample_index", 0)
        if not dataset_id:
            raise HTTPException(status_code=400, detail="dataset_id is required")

        result = xai_service.local_explanation(db, dataset_id, model_id, sample_index)
        if result["status"] in ("unsupported", "unavailable", "error"):
            raise HTTPException(status_code=400, detail=result.get("reason", "Explanation not available"))
        return json_safe(result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except HTTPException:
        raise
    except Exception:
        logger.exception("Explainability request failed")
        raise HTTPException(status_code=500, detail="An internal error occurred. Please try again or contact support if the issue persists.")
