"""
Tests for AutoML Engine — problem detection, feature analysis, model selection.
"""

import numpy as np
import pandas as pd
import pytest
from backend.core.automl_engine import AutoMLEngine


@pytest.fixture
def classification_df():
    rng = np.random.RandomState(42)
    n = 100
    return pd.DataFrame({
        "feature1": rng.randn(n),
        "feature2": rng.randn(n),
        "feature3": rng.randint(0, 5, n),
        "category": rng.choice(["A", "B", "C"], n),
        "target": rng.choice([0, 1], n),
    })


@pytest.fixture
def regression_df():
    rng = np.random.RandomState(42)
    n = 100
    return pd.DataFrame({
        "x1": rng.randn(n),
        "x2": rng.randn(n),
        "x3": rng.randn(n),
        "price": rng.uniform(10, 100, n),
    })


@pytest.fixture
def tiny_df():
    return pd.DataFrame({"a": [1, 2], "b": [3, 4], "target": [0, 1]})


@pytest.fixture
def ambiguous_df():
    rng = np.random.RandomState(42)
    n = 100
    return pd.DataFrame({
        "a": rng.randn(n),
        "b": rng.randn(n),
        "target": rng.choice(range(25), n),
    })


def test_detect_classification(classification_df):
    engine = AutoMLEngine()
    result = engine.detect_problem(classification_df, target_column="target")
    assert result["problem_type"] == "classification"
    assert result["target"] == "target"


def test_detect_regression(regression_df):
    engine = AutoMLEngine()
    result = engine.detect_problem(regression_df, target_column="price")
    assert result["problem_type"] == "regression"
    assert result["target"] == "price"


def test_auto_detect_target_classification(classification_df):
    engine = AutoMLEngine()
    result = engine.detect_problem(classification_df)
    assert result["problem_type"] == "classification"
    assert result["auto_detected"] is True


def test_auto_detect_target_regression(regression_df):
    engine = AutoMLEngine()
    result = engine.detect_problem(regression_df)
    assert result["problem_type"] == "regression"
    assert result["auto_detected"] is True


def test_explicit_target(classification_df):
    engine = AutoMLEngine()
    result = engine.detect_problem(classification_df, target_column="feature1", user_problem_type="regression")
    assert result["problem_type"] == "regression"
    assert result["target"] == "feature1"
    assert result["auto_detected"] is False


def test_invalid_target(classification_df):
    engine = AutoMLEngine()
    with pytest.raises(ValueError, match="not found"):
        engine.detect_problem(classification_df, target_column="nonexistent")


def test_tiny_dataset(tiny_df):
    engine = AutoMLEngine()
    with pytest.raises(ValueError, match="too small"):
        engine.run(tiny_df, target_column="target", problem_type="classification")


def test_feature_analysis(classification_df):
    engine = AutoMLEngine()
    result = engine.analyze_features(classification_df, target="target")
    assert "feature_columns" in result
    assert "numeric_columns" in result
    assert "categorical_columns" in result
    assert "target" not in result["feature_columns"]


def test_run_classification(classification_df):
    engine = AutoMLEngine()
    result = engine.run(classification_df, target_column="target", problem_type="classification")
    assert result["problem_type"] == "classification"
    assert result["models_tested"] > 0
    assert result["best_model"] is not None
    assert len(result["results"]) > 0
    best = result["results"][0]
    assert "accuracy" in best.get("metrics", {})


def test_run_regression(regression_df):
    engine = AutoMLEngine()
    result = engine.run(regression_df, target_column="price", problem_type="regression")
    assert result["problem_type"] == "regression"
    assert result["models_tested"] > 0
    assert result["best_model"] is not None
    best = result["results"][0]
    assert "r2" in best.get("metrics", {})


def test_ambiguous_target(ambiguous_df):
    engine = AutoMLEngine()
    result = engine.detect_problem(ambiguous_df)
    # 25 unique integer values — above CLASSIFICATION_THRESHOLD_UNIQUE, so regression
    assert result["problem_type"] == "regression"
    assert result["auto_detected"] is True
