"""
Business Dashboard API Routes — Aggregated intelligence for business users.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from backend.db.session import get_db
from backend.services import business_decision_service

router = APIRouter()


@router.get("/overview/{dataset_id}")
async def get_business_overview(dataset_id: str, db: Session = Depends(get_db)):
    try:
        return business_decision_service.get_overview(dataset_id, db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/health/{dataset_id}")
async def get_data_health(dataset_id: str):
    try:
        return business_decision_service.get_data_health(dataset_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/models/{dataset_id}")
async def get_model_performance(dataset_id: str, db: Session = Depends(get_db)):
    try:
        return business_decision_service.get_model_performance(dataset_id, db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/predictions/{dataset_id}/{model_id}")
async def get_prediction_insights(dataset_id: str, model_id: str):
    try:
        return business_decision_service.get_prediction_insights(dataset_id, model_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/risk/{dataset_id}/{model_id}")
async def get_risk_summary(dataset_id: str, model_id: str, sample_count: int = Query(default=50, ge=1, le=500)):
    return business_decision_service.get_risk_summary(dataset_id, model_id, sample_count)


@router.get("/drivers/{dataset_id}/{model_id}")
async def get_top_drivers(dataset_id: str, model_id: str):
    return business_decision_service.get_top_drivers(dataset_id, model_id)


@router.get("/recommendations/{dataset_id}/{model_id}")
async def get_recommendations(dataset_id: str, model_id: str):
    return business_decision_service.get_recommendations_summary(dataset_id, model_id)


@router.get("/decision/{dataset_id}")
async def get_business_decision(dataset_id: str, model_id: str = Query(default=None), db: Session = Depends(get_db)):
    try:
        return business_decision_service.get_business_decision(dataset_id, model_id, db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/executive/{dataset_id}")
async def get_executive_summary(dataset_id: str, model_id: str = Query(default=None), db: Session = Depends(get_db)):
    try:
        return business_decision_service.get_executive_summary(dataset_id, model_id, db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/status/{dataset_id}")
async def get_decision_status(dataset_id: str, model_id: str = Query(default=None), db: Session = Depends(get_db)):
    try:
        decision = business_decision_service.get_business_decision(dataset_id, model_id, db)
        return {
            "status": decision["decision"]["status"],
            "quality_score": decision["overview"]["quality_score"],
            "best_metric": decision["overview"].get("best_metric"),
            "high_risk_pct": decision["risk_summary"].get("high_risk_pct", 0),
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
