"""
Tests for Decision Intelligence — insights, risk, recommendations, what-if, scenarios.
"""

import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.datasets import make_classification

from backend.core.decision_engine import DecisionEngine
from backend.core.recommendation_engine import RecommendationEngine


# ------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------

@pytest.fixture
def clf_data():
    X, y = make_classification(n_samples=100, n_features=4, random_state=42)
    cols = [f"f{i}" for i in range(X.shape[1])]
    return pd.DataFrame(X, columns=cols), y


@pytest.fixture
def trained_clf(clf_data):
    X, y = clf_data
    model = RandomForestClassifier(random_state=42, n_estimators=10)
    model.fit(X, y)
    return model


@pytest.fixture
def trained_logistic(clf_data):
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
def trained_reg(reg_data):
    X, y = reg_data
    model = RandomForestRegressor(random_state=42, n_estimators=10)
    model.fit(X, y)
    return model


# ------------------------------------------------------------------
# Prediction insights
# ------------------------------------------------------------------

def test_classification_insights_with_proba():
    y_pred = np.array([0, 1, 1, 0, 1])
    y_proba = np.array([[0.9, 0.1], [0.2, 0.8], [0.3, 0.7], [0.85, 0.15], [0.4, 0.6]])
    result = DecisionEngine.classification_insights(y_pred, y_proba)
    assert result["total_predictions"] == 5
    assert result["average_confidence"] > 0
    assert "class_distribution" in result


def test_classification_insights_without_proba():
    y_pred = np.array([0, 1, 1, 0])
    result = DecisionEngine.classification_insights(y_pred)
    assert result["total_predictions"] == 4
    assert result["average_confidence"] is None
    assert result["low_confidence_count"] == 0


def test_regression_insights():
    y_pred = np.array([10.5, 12.3, 8.7, 15.0, 100.0])
    result = DecisionEngine.regression_insights(y_pred)
    assert result["total_predictions"] == 5
    assert result["mean"] > 0
    assert result["min"] < result["max"]
    assert "percentile_25" in result
    assert "percentile_75" in result


# ------------------------------------------------------------------
# Risk scoring
# ------------------------------------------------------------------

def test_risk_low():
    risk = DecisionEngine.risk_score(0.95)
    assert risk["level"] == "LOW"
    assert risk["score"] <= 25


def test_risk_medium():
    risk = DecisionEngine.risk_score(0.3)
    assert risk["level"] == "MEDIUM"
    assert 25 < risk["score"] <= 50


def test_risk_high():
    risk = DecisionEngine.risk_score(0.05, uncertainty=0.9)
    assert risk["level"] == "HIGH"
    assert 50 < risk["score"] <= 75


def test_risk_critical():
    risk = DecisionEngine.risk_score(0.01, uncertainty=0.95, outlier_flag=True)
    assert risk["level"] == "CRITICAL"
    assert risk["score"] > 75


def test_risk_with_uncertainty():
    risk = DecisionEngine.risk_score(0.7, uncertainty=0.8)
    assert risk["score"] > 0
    assert "components" in risk


def test_risk_with_outlier():
    risk = DecisionEngine.risk_score(0.7, outlier_flag=True)
    assert risk["components"]["outlier_score"] == 100


def test_batch_risk_scores():
    probs = [0.9, 0.5, 0.01]
    uncerts = [0.1, 0.5, 0.95]
    outliers = [False, False, True]
    results = DecisionEngine.batch_risk_scores(probs, uncerts, outliers)
    assert len(results) == 3
    assert results[0]["level"] == "LOW"
    assert results[2]["level"] == "CRITICAL"


# ------------------------------------------------------------------
# What-if analysis
# ------------------------------------------------------------------

def test_what_if_classification(trained_clf, clf_data):
    X, _ = clf_data
    original = X.iloc[0].to_dict()
    result = DecisionEngine.what_if(
        trained_clf, original, {"f0": 2.0}, list(X.columns), "classification"
    )
    assert "original_prediction" in result
    assert "new_prediction" in result
    assert "changed_features" in result
    assert len(result["changed_features"]) == 1
    assert result["changed_features"][0]["feature"] == "f0"


def test_what_if_regression(trained_reg, reg_data):
    X, _ = reg_data
    original = X.iloc[0].to_dict()
    result = DecisionEngine.what_if(
        trained_reg, original, {"x1": 5.0}, list(X.columns), "regression"
    )
    assert "original_prediction" in result
    assert "new_prediction" in result
    assert result["prediction_change"] is not None


def test_what_if_no_change(trained_clf, clf_data):
    X, _ = clf_data
    original = X.iloc[0].to_dict()
    result = DecisionEngine.what_if(
        trained_clf, original, {}, list(X.columns), "classification"
    )
    assert result["original_prediction"] == result["new_prediction"]


# ------------------------------------------------------------------
# Scenario comparison
# ------------------------------------------------------------------

def test_compare_scenarios(trained_reg, reg_data):
    X, _ = reg_data
    baseline = X.iloc[0].to_dict()
    scenarios = [
        {"name": "increase x1", "changes": {"x1": 5.0}},
        {"name": "decrease x2", "changes": {"x2": -3.0}},
    ]
    result = DecisionEngine.compare_scenarios(
        trained_reg, baseline, scenarios, list(X.columns), "regression"
    )
    assert "baseline_prediction" in result
    assert len(result["scenarios"]) == 2
    assert result["scenarios"][0]["scenario_name"] == "increase x1"


# ------------------------------------------------------------------
# Decision summary
# ------------------------------------------------------------------

def test_decision_summary():
    pred_result = {"prediction": 1, "confidence": 0.85}
    risk = {"score": 30, "level": "MEDIUM"}
    recommendations = [
        {"priority": "HIGH", "category": "RISK", "title": "Test", "recommendation": "Do X", "reason": "Because", "supporting_features": []}
    ]
    model_info = {"model_name": "Random Forest", "model_type": "random_forest", "problem_type": "classification"}

    result = DecisionEngine.decision_summary(pred_result, risk, recommendations, model_info)
    assert result["model"] == "Random Forest"
    assert result["risk_summary"]["level"] == "MEDIUM"
    assert len(result["recommendations"]) == 1
    assert len(result["decision_notes"]) > 0


def test_decision_notes_critical():
    risk = {"level": "CRITICAL", "score": 85}
    notes = DecisionEngine._decision_notes(risk, [])
    assert "Immediate" in notes[0]


# ------------------------------------------------------------------
# Recommendations
# ------------------------------------------------------------------

def test_risk_recommendations():
    risk = {"level": "HIGH", "score": 65}
    recs = RecommendationEngine._risk_recommendations(risk, {})
    assert len(recs) == 1
    assert recs[0]["priority"] == "HIGH"
    assert recs[0]["category"] == "RISK"


def test_feature_recommendations():
    importance = [
        {"feature": "a", "importance": 0.5},
        {"feature": "b", "importance": 0.3},
    ]
    recs = RecommendationEngine._feature_recommendations(importance)
    assert len(recs) >= 1
    assert recs[0]["category"] == "FEATURE"


def test_prediction_recommendations_regression():
    recs = RecommendationEngine._prediction_recommendations(
        150.0, "regression", {"regression_upper": 100.0}
    )
    assert len(recs) == 1
    assert recs[0]["category"] == "OUTLIER"


def test_generate_full():
    risk = {"level": "MEDIUM", "score": 40}
    importance = [{"feature": "x", "importance": 0.9}]
    recs = RecommendationEngine.generate_from_prediction(
        1, risk, importance, problem_type="classification"
    )
    assert isinstance(recs, list)
    assert len(recs) >= 1


def test_automl_recommendations():
    automl_results = {"best_model": "random_forest", "models_tested": 8, "primary_metric": "accuracy", "results": []}
    recs = RecommendationEngine.generate_from_automl(automl_results)
    assert len(recs) >= 1
    assert recs[0]["category"] == "MODEL"


# ------------------------------------------------------------------
# Invalid feature handling
# ------------------------------------------------------------------

def test_what_if_invalid_feature(trained_clf, clf_data):
    X, _ = clf_data
    original = X.iloc[0].to_dict()
    with pytest.raises(ValueError, match="not found"):
        DecisionEngine.what_if(
            trained_clf, original, {"nonexistent": 1.0}, list(X.columns), "classification"
        )
