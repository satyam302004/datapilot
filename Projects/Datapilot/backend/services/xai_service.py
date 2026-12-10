"""
XAI Service — Orchestration for Explainable AI.
"""

from backend.stores import trained_models
from backend.services import dataset_service, experiment_service
from backend.core.xai_engine import XAIEngine
from backend.core.model_storage import load_model
from backend.core.model_pipeline import unwrap_pipeline, transform_features
from backend.db.repositories import model_metadata_repo


def _load_model_obj(db, model_id: str):
    """Model from memory, or from its persisted artifact if the process
    restarted (or it's an AutoML model never loaded into memory here)."""
    if model_id in trained_models:
        return trained_models[model_id]
    meta = model_metadata_repo.get_by_experiment(db, model_id)
    if meta and meta.artifact_path:
        return load_model(meta.artifact_path)
    raise ValueError(f"Model '{model_id}' not found in memory or on disk")


def _resolve_target_column(db, model_id: str) -> str | None:
    """The model's target column, from its experiment record — never
    guessed, since XAI must exclude exactly the column the model was
    trained to predict."""
    exp = experiment_service.get_experiment(db, model_id)
    return (exp.get("target_column") or None) if exp else None


def global_explanation(db, dataset_id: str, model_id: str, model_obj=None) -> dict:
    df = dataset_service.get_df(db, dataset_id)
    if df is None:
        raise ValueError(f"Dataset '{dataset_id}' not found")
    if model_obj is None:
        model_obj = _load_model_obj(db, model_id)

    target_column = _resolve_target_column(db, model_id)
    feature_cols = [c for c in df.columns if c != target_column]
    raw_X = df[feature_cols]
    estimator, _ = unwrap_pipeline(model_obj)
    X = transform_features(model_obj, raw_X)

    result = XAIEngine.global_explanation(estimator, X, list(X.columns), dataset_id, model_id)

    if result["status"] == "success":
        model_metadata_repo.update_shap_path(db, model_id, result.get("artifact_path"))

    return result


def local_explanation(db, dataset_id: str, model_id: str, sample_index: int,
                      model_obj=None, target_names: list | None = None) -> dict:
    df = dataset_service.get_df(db, dataset_id)
    if df is None:
        raise ValueError(f"Dataset '{dataset_id}' not found")
    if model_obj is None:
        model_obj = _load_model_obj(db, model_id)

    target_column = _resolve_target_column(db, model_id)
    feature_cols = [c for c in df.columns if c != target_column]
    raw_X = df[feature_cols]
    estimator, _ = unwrap_pipeline(model_obj)
    X = transform_features(model_obj, raw_X)

    return XAIEngine.local_explanation(estimator, X, sample_index, list(X.columns), model_id, dataset_id, target_names, display_df=raw_X)
