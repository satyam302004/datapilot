"""
Tests for XAI Engine — global and local explanations.
"""

import numpy as np
import pandas as pd
import pytest
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.datasets import make_classification

from backend.core.xai_engine import XAIEngine


@pytest.fixture
def clf_data():
    X, y = make_classification(n_samples=100, n_features=4, random_state=42)
    cols = [f"f{i}" for i in range(X.shape[1])]
    return pd.DataFrame(X, columns=cols), y


@pytest.fixture
def tree_clf(clf_data):
    X, y = clf_data
    model = DecisionTreeClassifier(random_state=42, max_depth=3)
    model.fit(X, y)
    return model


@pytest.fixture
def linear_clf(clf_data):
    X, y = clf_data
    model = LogisticRegression(random_state=42, max_iter=200)
    model.fit(X, y)
    return model


@pytest.fixture
def reg_data():
    rng = np.random.RandomState(42)
    X = pd.DataFrame(rng.randn(100, 3), columns=["x1", "x2", "x3"])
    y = X["x1"] * 2 + X["x2"] * -1 + rng.randn(100) * 0.1
    return X, y


@pytest.fixture
def tree_reg(reg_data):
    X, y = reg_data
    model = DecisionTreeRegressor(random_state=42, max_depth=3)
    model.fit(X, y)
    return model


def test_global_tree(tree_clf, clf_data):
    X, _ = clf_data
    result = XAIEngine.global_explanation(tree_clf, X, list(X.columns), "ds1", "m1")
    assert result["status"] == "success"
    assert len(result["feature_importance"]) == 4
    assert result["feature_importance"][0]["shap_importance"] >= 0


def test_local_tree(tree_clf, clf_data):
    X, _ = clf_data
    result = XAIEngine.local_explanation(tree_clf, X, 0, list(X.columns), "m1", "ds1")
    assert result["status"] == "success"
    assert result["sample_index"] == 0
    assert "predicted_value" in result
    assert len(result["contributions"]) == 4


def test_global_linear(linear_clf, clf_data):
    X, _ = clf_data
    result = XAIEngine.global_explanation(linear_clf, X, list(X.columns), "ds1", "m2")
    assert result["status"] == "success"
    assert len(result["feature_importance"]) == 4


def test_local_linear(linear_clf, clf_data):
    X, _ = clf_data
    result = XAIEngine.local_explanation(linear_clf, X, 0, list(X.columns), "m2", "ds1")
    assert result["status"] == "success"
    assert result["sample_index"] == 0


def test_local_out_of_range(tree_clf, clf_data):
    X, _ = clf_data
    result = XAIEngine.local_explanation(tree_clf, X, 999, list(X.columns), "m1", "ds1")
    assert result["status"] == "error"
    assert "out of range" in result["reason"]


def test_global_regression(tree_reg, reg_data):
    X, _ = reg_data
    result = XAIEngine.global_explanation(tree_reg, X, list(X.columns), "ds1", "m3")
    assert result["status"] == "success"
    assert len(result["feature_importance"]) == 3


def test_unsupported_model_type():
    class FakeModel:
        pass
    X = pd.DataFrame({"a": [1, 2, 3]})
    result = XAIEngine.global_explanation(FakeModel(), X, ["a"], "ds1", "m4")
    assert result["status"] == "unsupported"


def test_is_supported():
    assert XAIEngine.is_supported(DecisionTreeClassifier())
    assert XAIEngine.is_supported(LinearRegression())
    assert XAIEngine.is_supported(LogisticRegression())
    assert not XAIEngine.is_supported(type("Fake", (), {})())
