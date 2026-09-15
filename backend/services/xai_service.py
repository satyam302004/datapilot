"""
XAI Service — Orchestration for Explainable AI.
"""

import pandas as pd
from backend.stores import datasets, trained_models
from backend.core.xai_engine import XAIEngine
from backend.db.repositories import model_metadata_repo


def global_explanation(db, dataset_id: str, model_id: str, model_obj=None) -> dict:
    if dataset_id not in datasets:
        raise ValueError(f"Dataset '{dataset_id}' not found in memory")
    if model_obj is None:
        model_obj = trained_models.get(model_id)
    if model_obj is None:
        raise ValueError(f"Model '{model_id}' not found in memory")

    df = datasets[dataset_id]["df"]
    feature_cols = [c for c in df.columns if c not in (datasets[dataset_id].get("target_column", ""),)]
    X = df[feature_cols].select_dtypes(include=["number"]).fillna(0)

    result = XAIEngine.global_explanation(model_obj, X, list(X.columns), dataset_id, model_id)

    if result["status"] == "success":
        model_metadata_repo.update_shap_path(db, model_id, result.get("artifact_path"))

    return result


def local_explanation(db, dataset_id: str, model_id: str, sample_index: int,
                      model_obj=None, target_names: list | None = None) -> dict:
    if dataset_id not in datasets:
        raise ValueError(f"Dataset '{dataset_id}' not found in memory")
    if model_obj is None:
        model_obj = trained_models.get(model_id)
    if model_obj is None:
        raise ValueError(f"Model '{model_id}' not found in memory")

    df = datasets[dataset_id]["df"]
    feature_cols = [c for c in df.columns if c not in (datasets[dataset_id].get("target_column", ""),)]
    X = df[feature_cols].select_dtypes(include=["number"]).fillna(0)

    return XAIEngine.local_explanation(model_obj, X, sample_index, list(X.columns), model_id, dataset_id, target_names)
