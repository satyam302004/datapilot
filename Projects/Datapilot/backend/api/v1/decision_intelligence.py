"""
Decision Intelligence API Routes
"""

import logging

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.services import decision_service
from backend.core.serialization import json_safe

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/{model_id}/summary")
async def get_decision_summary(model_id: str, dataset_id: str, sample_index: int = 0,
                               db: Session = Depends(get_db)):
    try:
        result = decision_service.decision_summary(dataset_id, model_id, sample_index)
        return json_safe(result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception:
        logger.exception("Decision intelligence request failed")
        raise HTTPException(status_code=500, detail="An internal error occurred. Please try again or contact support if the issue persists.")


@router.post("/{model_id}/predict")
async def prediction_insights(model_id: str, config: dict, db: Session = Depends(get_db)):
    try:
        dataset_id = config.get("dataset_id")
        if not dataset_id:
            raise HTTPException(status_code=400, detail="dataset_id is required")
        result = decision_service.prediction_insights(
            dataset_id, model_id,
            sample_index=config.get("sample_index", 0),
            feature_columns=config.get("feature_columns"),
        )
        return json_safe(result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception:
        logger.exception("Decision intelligence request failed")
        raise HTTPException(status_code=500, detail="An internal error occurred. Please try again or contact support if the issue persists.")


@router.post("/{model_id}/what-if")
async def what_if_analysis(model_id: str, config: dict, db: Session = Depends(get_db)):
    try:
        dataset_id = config.get("dataset_id")
        modified_features = config.get("modified_features", {})
        if not dataset_id:
            raise HTTPException(status_code=400, detail="dataset_id is required")
        if not modified_features:
            raise HTTPException(status_code=400, detail="modified_features is required")

        result = decision_service.what_if_analysis(
            dataset_id, model_id,
            sample_index=config.get("sample_index", 0),
            modified_features=modified_features,
        )
        return json_safe(result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        logger.exception("Decision intelligence request failed")
        raise HTTPException(status_code=500, detail="An internal error occurred. Please try again or contact support if the issue persists.")


@router.post("/{model_id}/scenarios")
async def scenario_comparison(model_id: str, config: dict, db: Session = Depends(get_db)):
    try:
        dataset_id = config.get("dataset_id")
        scenarios = config.get("scenarios", [])
        if not dataset_id:
            raise HTTPException(status_code=400, detail="dataset_id is required")
        if not scenarios:
            raise HTTPException(status_code=400, detail="scenarios list is required")

        result = decision_service.scenario_comparison(
            dataset_id, model_id,
            baseline_index=config.get("baseline_index", 0),
            scenarios=scenarios,
        )
        return json_safe(result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        logger.exception("Decision intelligence request failed")
        raise HTTPException(status_code=500, detail="An internal error occurred. Please try again or contact support if the issue persists.")


@router.post("/{model_id}/recommendations")
async def get_recommendations(model_id: str, config: dict, db: Session = Depends(get_db)):
    try:
        dataset_id = config.get("dataset_id")
        if not dataset_id:
            raise HTTPException(status_code=400, detail="dataset_id is required")

        result = decision_service.get_recommendations(
            dataset_id, model_id,
            sample_index=config.get("sample_index", 0),
            business_thresholds=config.get("business_thresholds"),
        )
        return json_safe(result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception:
        logger.exception("Decision intelligence request failed")
        raise HTTPException(status_code=500, detail="An internal error occurred. Please try again or contact support if the issue persists.")


@router.get("/{model_id}/risk")
async def risk_assessment(model_id: str, dataset_id: str, sample_index: int = 0,
                          db: Session = Depends(get_db)):
    try:
        result = decision_service.risk_assessment(dataset_id, model_id, sample_index)
        return json_safe(result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception:
        logger.exception("Decision intelligence request failed")
        raise HTTPException(status_code=500, detail="An internal error occurred. Please try again or contact support if the issue persists.")
