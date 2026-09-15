"""
Tests for Model Storage — artifact persistence.
"""

import os
import tempfile
import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression

from backend.core.model_storage import save_model, load_model, delete_model, _get_models_dir


@pytest.fixture
def trained_model():
    rng = np.random.RandomState(42)
    X = rng.randn(100, 4)
    y = (X[:, 0] > 0).astype(int)
    model = LogisticRegression(random_state=42, max_iter=200)
    model.fit(X, y)
    return model


def test_save_and_load_model(trained_model, tmp_path, monkeypatch):
    monkeypatch.setattr("backend.core.model_storage._get_models_dir", lambda: str(tmp_path))
    path = save_model(trained_model, "ds1", "exp1")
    assert os.path.exists(path)
    assert path.endswith(".joblib")
    loaded = load_model(path)
    assert type(loaded).__name__ == "LogisticRegression"


def test_load_nonexistent():
    with pytest.raises(FileNotFoundError):
        load_model("/nonexistent/path.joblib")


def test_delete_model(trained_model, tmp_path, monkeypatch):
    monkeypatch.setattr("backend.core.model_storage._get_models_dir", lambda: str(tmp_path))
    path = save_model(trained_model, "ds1", "exp2")
    assert delete_model(path) is True
    assert not os.path.exists(path)


def test_delete_nonexistent():
    assert delete_model("/nonexistent/path.joblib") is False
