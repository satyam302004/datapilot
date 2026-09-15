"""
Model Artifact Storage — Filesystem-based model persistence.

Stores model binaries in storage/models/{dataset_id}/{experiment_id}.joblib
and metadata in PostgreSQL via ModelMetadata.
"""

import os
import uuid
import joblib
import pandas as pd

MODELS_DIR = os.path.join("storage", "models")


def _ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def save_model(model, dataset_id: str, experiment_id: str) -> str:
    _ensure_dir(os.path.join(MODELS_DIR, dataset_id))
    filename = f"{experiment_id}.joblib"
    path = os.path.join(MODELS_DIR, dataset_id, filename)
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
