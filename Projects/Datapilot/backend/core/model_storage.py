"""
Model Artifact Storage — Filesystem-based model persistence.

Stores model binaries in storage/models/{dataset_id}/{experiment_id}.joblib
and metadata in PostgreSQL via ModelMetadata.
"""

import os
import joblib

from backend.config import settings


def _get_models_dir() -> str:
    return os.path.join(str(settings.STORAGE_DIR), "models")


def _ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def save_model(model, dataset_id: str, experiment_id: str) -> str:
    models_dir = _get_models_dir()
    _ensure_dir(os.path.join(models_dir, dataset_id))
    filename = f"{experiment_id}.joblib"
    path = os.path.join(models_dir, dataset_id, filename)
    joblib.dump(model, path)
    return path


def load_model(path: str):
    if not os.path.exists(path):
        raise FileNotFoundError(f"Model artifact not found: {path}")
    return joblib.load(path)


def delete_model(path: str) -> bool:
    if os.path.exists(path):
        os.remove(path)
        return True
    return False
