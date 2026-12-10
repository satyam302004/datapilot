"""
AutoML Service — Orchestration layer for AutoML runs.
"""

import uuid

from backend.stores import datasets, trained_models
from backend.services import dataset_service
from backend.core.automl_engine import AutoMLEngine
from backend.core.model_storage import save_model
from backend.db.repositories import experiment_repo, model_metadata_repo


def run_automl(db, dataset_id: str, target_column: str | None = None,
               problem_type: str | None = None, primary_metric: str | None = None,
               test_size: float = 0.2, auto_tune: bool = False) -> dict:

    df = dataset_service.get_df(db, dataset_id)
    if df is None:
        raise ValueError(f"Dataset '{dataset_id}' not found")

    engine = AutoMLEngine()
    result = engine.run(df, target_column, problem_type, primary_metric, test_size, auto_tune)

    best_result = result["results"][0] if result["results"] and not result["results"][0].get("error") else None
    best_model_obj = best_result.get("model_obj") if best_result else None

    run_id = uuid.uuid4().hex[:12]
    experiment_id = None

    if best_model_obj:
        exp = experiment_repo.create_experiment(
            db,
            id=run_id,
            model_id=run_id,
            dataset_id=dataset_id,
            dataset_name=datasets[dataset_id]["name"],
            model_type=best_result.get("model_type", "unknown"),
            problem_type=result["problem_type"],
            metrics=best_result.get("metrics", {}),
            params=best_result.get("best_params") or {},
            feature_columns=result["features_used"],
            target_column=result["target"],
        )
        experiment_id = exp.id
        trained_models[run_id] = best_model_obj

        artifact_path = save_model(best_model_obj, dataset_id, experiment_id)
        model_metadata_repo.create_model_metadata(
            db,
            experiment_id=experiment_id,
            dataset_id=dataset_id,
            model_name=best_result.get("model_type", "unknown"),
            problem_type=result["problem_type"],
            target_column=result["target"],
            metrics=best_result.get("metrics", {}),
            artifact_path=artifact_path,
        )

    clean_results = []
    for r in result["results"]:
        entry = {k: v for k, v in r.items() if k != "model_obj"}
        clean_results.append(entry)

    return {
        "run_id": run_id,
        "experiment_id": experiment_id,
        "problem_type": result["problem_type"],
        "target": result["target"],
        "primary_metric": result["primary_metric"],
        "models_tested": result["models_tested"],
        "best_model": result["best_model"],
        "feature_analysis": result["feature_analysis"],
        "results": clean_results,
    }


def get_automl_result(db, run_id: str) -> dict | None:
    exp = experiment_repo.get_experiment(db, run_id)
    if not exp:
        return None
    meta = model_metadata_repo.get_by_experiment(db, run_id)
    return {
        "run_id": exp.id,
        "experiment_id": exp.id,
        "model_type": exp.model_type,
        "problem_type": exp.problem_type,
        "target_column": exp.target_column,
        "metrics": exp.metrics or {},
        "artifact_path": meta.artifact_path if meta else None,
        "created_at": exp.created_at.isoformat() if exp.created_at else None,
    }
