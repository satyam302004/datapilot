"""
DataPilot AI — Model Training API Routes
"""

import uuid

from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.services import experiment_service
from backend.stores import datasets, trained_models, ml_engine
from backend.core.preflight import preflight_checks
from backend.core.automl_engine import AutoMLEngine
from backend.core.evaluation_engine import EvaluationEngine

router = APIRouter()


@router.get("/available")
async def available_models(problem_type: str = Query(default="classification")):
    """Models the ML engine can train for a problem type (single source of truth)."""
    if problem_type not in ("classification", "regression"):
        raise HTTPException(
            status_code=400,
            detail="problem_type must be 'classification' or 'regression'",
        )
    return {
        "problem_type": problem_type,
        "models": ml_engine.get_available_models(problem_type),
    }


@router.get("/detect")
async def detect_problem(
    dataset_id: str = Query(...),
    target_column: str | None = Query(default=None),
):
    """Detect the problem type (and optionally suggest a target) for a dataset.

    Reuses the existing AutoML detection logic — no new detection rules.
    """
    if dataset_id not in datasets:
        raise HTTPException(status_code=404, detail="Dataset not found")
    df = datasets[dataset_id]["df"]
    try:
        result = AutoMLEngine().detect_problem(df, target_column=target_column)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {
        "problem_type": result["problem_type"],
        "target": result["target"],
        "auto_detected": result["auto_detected"],
        "target_provided": bool(target_column),
    }


@router.post("/train")
async def train_model(config: dict, db: Session = Depends(get_db)):
    """Train a model with given configuration"""
    try:
        dataset_id = config.get("dataset_id")
        if dataset_id not in datasets:
            raise HTTPException(status_code=404, detail="Dataset not found")

        df = datasets[dataset_id]["df"]
        target_column = config.get("target_column")
        feature_columns = config.get("feature_columns")

        # Run pre-flight checks
        checks = preflight_checks(df, target_column, feature_columns)

        result = ml_engine.train_model(
            df=df,
            target_column=target_column,
            feature_columns=feature_columns,
            model_type=config.get("model_type", "random_forest"),
            problem_type=config.get("problem_type", "classification"),
            test_size=config.get("test_size", 0.2),
            hyperparams=config.get("hyperparams", {}),
        )

        model_id = str(uuid.uuid4())[:8]
        trained_models[model_id] = result["model_obj"]

        experiment = experiment_service.log_experiment(
            db=db,
            model_id=model_id,
            dataset_name=datasets[dataset_id]["name"],
            model_type=config.get("model_type", "random_forest"),
            problem_type=config.get("problem_type", "classification"),
            metrics=result["metrics"],
            params=config.get("hyperparams", {}),
            feature_columns=feature_columns or [],
            target_column=target_column or "",
            dataset_id=dataset_id,
        )

        return {
            "model_id": model_id,
            "experiment": experiment,
            "metrics": result["metrics"],
            "feature_importance": result.get("feature_importance", []),
            "confusion_matrix": result.get("confusion_matrix"),
            "classification_report": result.get("classification_report"),
            "predictions_sample": result.get("predictions_sample", []),
            "warnings": checks["warnings"],
            "suggestions": checks["suggestions"],
            "preflight_info": checks["info"],
            "message": f"Model trained successfully! Model ID: {model_id}",
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/compare")
async def compare_models(config: dict, db: Session = Depends(get_db)):
    """Train and compare multiple models"""
    try:
        dataset_id = config.get("dataset_id")
        if dataset_id not in datasets:
            raise HTTPException(status_code=404, detail="Dataset not found")

        df = datasets[dataset_id]["df"]
        target_column = config.get("target_column")
        feature_columns = config.get("feature_columns")
        model_types = config.get("model_types", ["random_forest", "logistic_regression"])
        problem_type = config.get("problem_type") or "classification"

        # Run pre-flight checks
        checks = preflight_checks(df, target_column, feature_columns)

        results = ml_engine.compare_models(
            df=df,
            target_column=target_column,
            feature_columns=feature_columns,
            model_types=model_types,
            problem_type=problem_type,
            test_size=config.get("test_size", 0.2),
        )

        for r in results:
            model_id = str(uuid.uuid4())[:8]
            trained_models[model_id] = r.pop("model_obj", None)
            r["model_id"] = model_id
            experiment_service.log_experiment(
                db=db,
                model_id=model_id,
                dataset_name=datasets[dataset_id]["name"],
                model_type=r["model_type"],
                problem_type=problem_type,
                metrics=r["metrics"],
                params={},
                feature_columns=feature_columns or [],
                target_column=target_column or "",
                dataset_id=dataset_id,
            )

        successful = [r for r in results if not r.get("error")]
        return {
            "results": results,
            # Comparison metadata for the UI (descriptive, no new semantics)
            "problem_type": problem_type,
            "target_column": target_column,
            "primary_metric": EvaluationEngine.primary_metric_for(problem_type),
            "primary_metric_direction": "higher",
            "models_compared": len(successful),
            "models_tested": len(results),
            "warnings": checks["warnings"],
            "suggestions": checks["suggestions"],
            "preflight_info": checks["info"],
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
