"""
Tests for Evaluation Engine — metrics, ranking, feature importance.
"""

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.datasets import make_classification

from backend.core.evaluation_engine import EvaluationEngine


@pytest.fixture
def clf_data():
    X, y = make_classification(n_samples=100, n_features=4, random_state=42)
    return X, y


@pytest.fixture
def reg_data():
    rng = np.random.RandomState(42)
    X = rng.randn(100, 3)
    y = X @ np.array([1.5, -2.0, 0.5]) + rng.randn(100) * 0.1
    return X, y


@pytest.fixture
def trained_clf(clf_data):
    X, y = clf_data
    model = LogisticRegression(random_state=42, max_iter=200)
    model.fit(X, y)
    return model, X, y


@pytest.fixture
def trained_reg(reg_data):
    X, y = reg_data
    model = LinearRegression()
    model.fit(X, y)
    return model, X, y


def test_classification_metrics(clf_data):
    X, y = clf_data
    model = RandomForestClassifier(random_state=42, n_estimators=10)
    model.fit(X, y)
    y_pred = model.predict(X)
    y_proba = model.predict_proba(X)
    metrics = EvaluationEngine.classification_metrics(y, y_pred, y_proba)
    assert "accuracy" in metrics
    assert "precision" in metrics
    assert "recall" in metrics
    assert "f1" in metrics
    assert "auc_roc" in metrics
    assert 0 <= metrics["accuracy"] <= 1


def test_regression_metrics(reg_data):
    X, y = reg_data
    model = LinearRegression()
    model.fit(X, y)
    y_pred = model.predict(X)
    metrics = EvaluationEngine.regression_metrics(y, y_pred)
    assert "mae" in metrics
    assert "mse" in metrics
    assert "rmse" in metrics
    assert "r2" in metrics
    assert metrics["r2"] > 0.5


def test_confusion_matrix(clf_data):
    X, y = clf_data
    model = RandomForestClassifier(random_state=42, n_estimators=10)
    model.fit(X, y)
    y_pred = model.predict(X)
    cm = EvaluationEngine.confusion_matrix(y, y_pred)
    assert isinstance(cm, list)
    assert len(cm) == 2
    assert all(len(row) == 2 for row in cm)


def test_classification_report(clf_data):
    X, y = clf_data
    model = RandomForestClassifier(random_state=42, n_estimators=10)
    model.fit(X, y)
    y_pred = model.predict(X)
    cr = EvaluationEngine.classification_report(y, y_pred)
    assert isinstance(cr, dict)
    assert "accuracy" in cr


def test_primary_metric_classification():
    assert EvaluationEngine.primary_metric_for("classification") == "accuracy"
    assert EvaluationEngine.primary_metric_for("classification", "f1") == "f1"
    assert EvaluationEngine.primary_metric_for("classification", "invalid") == "accuracy"


def test_primary_metric_regression():
    assert EvaluationEngine.primary_metric_for("regression") == "r2"
    assert EvaluationEngine.primary_metric_for("regression", "rmse") == "rmse"
    assert EvaluationEngine.primary_metric_for("regression", "invalid") == "r2"


def test_rank_models(clf_data):
    X, y = clf_data
    results = []
    for name, ModelClass in [("rf", RandomForestClassifier), ("lr", LogisticRegression)]:
        m = ModelClass(n_estimators=10, random_state=42) if name == "rf" else ModelClass(max_iter=200, random_state=42)
        m.fit(X, y)
        y_pred = m.predict(X)
        metrics = EvaluationEngine.classification_metrics(y, y_pred)
        results.append({"model_type": name, "metrics": metrics})

    ranked = EvaluationEngine.rank_models(results, "classification", "accuracy")
    assert len(ranked) == 2
    assert ranked[0]["rank"] == 1
    assert ranked[0]["_rank_score"] >= ranked[1]["_rank_score"]


def test_feature_importance(trained_clf):
    model, X, y = trained_clf
    importance = EvaluationEngine.feature_importance(model, [f"f{i}" for i in range(X.shape[1])])
    assert isinstance(importance, list)
    assert len(importance) == 4
    assert importance[0]["importance"] >= importance[-1]["importance"]


def test_invalid_metric_uses_default():
    assert EvaluationEngine.primary_metric_for("classification", "not_a_metric") == "accuracy"
