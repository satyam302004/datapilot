"""
Evaluation Service — Unified evaluation for both manual training and AutoML.
"""

from backend.core.evaluation_engine import EvaluationEngine
from backend.core.ml_engine import MLEngine
from backend.stores import datasets


def evaluate_model(db, dataset_id: str, target_column: str, model_type: str,
                   problem_type: str, feature_columns: list | None = None,
                   test_size: float = 0.2, hyperparams: dict | None = None) -> dict:

    if dataset_id not in datasets:
        raise ValueError(f"Dataset '{dataset_id}' not found in memory")

    df = datasets[dataset_id]["df"]
    ml = MLEngine()
    result = ml.train_model(
        df=df, target_column=target_column, feature_columns=feature_columns,
        model_type=model_type, problem_type=problem_type, test_size=test_size,
        hyperparams=hyperparams,
    )

    return {
        "model_name": result["model_name"],
        "model_type": result["model_type"],
        "problem_type": problem_type,
        "target": target_column,
        "metrics": result["metrics"],
        "confusion_matrix": result.get("confusion_matrix"),
        "classification_report": result.get("classification_report"),
        "feature_importance": result.get("feature_importance", []),
        "predictions_sample": result.get("predictions_sample", []),
        "cv_mean": result["metrics"].get("cv_mean"),
        "cv_std": result["metrics"].get("cv_std"),
    }
