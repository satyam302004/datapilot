"""
DataPilot AI — Model Training API Routes
"""

import uuid

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.services import experiment_service
from backend.stores import datasets, trained_models, ml_engine

router = APIRouter()


@router.post("/train")
async def train_model(config: dict, db: Session = Depends(get_db)):
    """Train a model with given configuration"""
    try:
        dataset_id = config.get("dataset_id")
        if dataset_id not in datasets:
            raise HTTPException(status_code=404, detail="Dataset not found")

        df = datasets[dataset_id]["df"]

        result = ml_engine.train_model(
            df=df,
            target_column=config.get("target_column"),
            feature_columns=config.get("feature_columns"),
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
            feature_columns=config.get("feature_columns", []),
            target_column=config.get("target_column", ""),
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
        model_types = config.get("model_types", ["random_forest", "logistic_regression"])

        results = ml_engine.compare_models(
            df=df,
            target_column=config.get("target_column"),
            feature_columns=config.get("feature_columns"),
            model_types=model_types,
            problem_type=config.get("problem_type", "classification"),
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
                problem_type=config.get("problem_type", "classification"),
                metrics=r["metrics"],
                params={},
                feature_columns=config.get("feature_columns", []),
                target_column=config.get("target_column", ""),
                dataset_id=dataset_id,
            )

        return {"results": results}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
