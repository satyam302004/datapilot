"""
Tests for Block 5 — Business Decision Service, Report Service, Business Dashboard API, Reports API.
"""

import os
import shutil
import tempfile
import pytest
import pandas as pd
import numpy as np
from unittest.mock import patch, MagicMock
from sqlalchemy.orm import Session
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.datasets import make_classification, make_regression

from backend.stores import datasets, trained_models
from backend.services import business_decision_service, report_service
from backend.core.decision_engine import DecisionEngine
from backend.db.session import get_db


# ------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------

@pytest.fixture
def clf_dataset_id():
    """Register a classification dataset + model in stores."""
    X, y = make_classification(n_samples=100, n_features=4, random_state=42)
    cols = [f"f{i}" for i in range(X.shape[1])]
    df = pd.DataFrame(X, columns=cols)
    df["target"] = y
    dataset_id = "test_clf_biz"
    datasets[dataset_id] = {
        "df": df,
        "name": "test_clf_biz",
        "target_column": "target",
        "columns": list(df.columns),
    }
    model = RandomForestClassifier(random_state=42, n_estimators=10)
    model.fit(df[cols], y)
    model_id = "test_clf_model_biz"
    trained_models[model_id] = model
    yield dataset_id, model_id, cols
    datasets.pop(dataset_id, None)
    trained_models.pop(model_id, None)


@pytest.fixture
def reg_dataset_id():
    """Register a regression dataset + model in stores."""
    rng = np.random.RandomState(42)
    X = pd.DataFrame(rng.randn(100, 3), columns=["x1", "x2", "x3"])
    y = X["x1"] * 2 + X["x2"] * -1 + rng.randn(100) * 0.1
    df = X.copy()
    df["target"] = y
    dataset_id = "test_reg_biz"
    datasets[dataset_id] = {
        "df": df,
        "name": "test_reg_biz",
        "target_column": "target",
        "columns": list(df.columns),
    }
    model = RandomForestRegressor(random_state=42, n_estimators=10)
    model.fit(X, y)
    model_id = "test_reg_model_biz"
    trained_models[model_id] = model
    yield dataset_id, model_id
    datasets.pop(dataset_id, None)
    trained_models.pop(model_id, None)


# ------------------------------------------------------------------
# Business Decision Service Tests
# ------------------------------------------------------------------

class TestDecisionStatus:
    def test_positive_status(self):
        status = business_decision_service.determine_decision_status(
            quality_score=85, model_metrics={"accuracy": 0.92},
            risk_counts={"LOW": 80, "MEDIUM": 15, "HIGH": 4, "CRITICAL": 1},
            high_risk_pct=0.05,
        )
        assert status == "POSITIVE"

    def test_caution_status(self):
        status = business_decision_service.determine_decision_status(
            quality_score=75, model_metrics={"accuracy": 0.80},
            risk_counts={"LOW": 60, "MEDIUM": 25, "HIGH": 10, "CRITICAL": 5},
            high_risk_pct=0.15,
        )
        assert status == "CAUTION"

    def test_attention_required_status(self):
        status = business_decision_service.determine_decision_status(
            quality_score=70, model_metrics={"accuracy": 0.70},
            risk_counts={"LOW": 40, "MEDIUM": 30, "HIGH": 20, "CRITICAL": 10},
            high_risk_pct=0.30,
        )
        assert status == "ATTENTION_REQUIRED"

    def test_critical_status(self):
        status = business_decision_service.determine_decision_status(
            quality_score=60, model_metrics={"accuracy": 0.55},
            risk_counts={"LOW": 30, "MEDIUM": 30, "HIGH": 25, "CRITICAL": 15},
            high_risk_pct=0.40,
        )
        assert status == "CRITICAL"

    def test_insufficient_data_low_quality(self):
        status = business_decision_service.determine_decision_status(
            quality_score=30, model_metrics={"accuracy": 0.45},
            risk_counts={"LOW": 50, "MEDIUM": 25, "HIGH": 15, "CRITICAL": 10},
            high_risk_pct=0.25,
        )
        assert status == "INSUFFICIENT_DATA"

    def test_insufficient_data_low_metric(self):
        status = business_decision_service.determine_decision_status(
            quality_score=50, model_metrics={"accuracy": 0.40},
            risk_counts={"LOW": 50, "MEDIUM": 25, "HIGH": 15, "CRITICAL": 10},
            high_risk_pct=0.25,
        )
        assert status == "INSUFFICIENT_DATA"


class TestGetOverview:
    def test_valid_dataset(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        overview = business_decision_service.get_overview(dataset_id)
        assert overview["dataset_name"] == "test_clf_biz"
        assert overview["rows"] == 100
        assert overview["columns"] == 5
        assert overview["quality_score"] > 0
        assert overview["models_trained"] >= 1

    def test_missing_dataset(self):
        with pytest.raises(ValueError, match="not found"):
            business_decision_service.get_overview("nonexistent_dataset")


class TestGetDataHealth:
    def test_valid_dataset(self, clf_dataset_id):
        dataset_id, _, _ = clf_dataset_id
        health = business_decision_service.get_data_health(dataset_id)
        assert "health_score" in health
        assert "missing" in health
        assert "duplicates" in health
        assert health["row_count"] == 100

    def test_missing_dataset(self):
        with pytest.raises(ValueError, match="not found"):
            business_decision_service.get_data_health("nonexistent")


class TestGetModelPerformance:
    def test_no_experiments(self, clf_dataset_id):
        dataset_id, _, _ = clf_dataset_id
        perf = business_decision_service.get_model_performance(dataset_id)
        assert "experiments" in perf
        assert perf["total"] == 0


class TestGetPredictionInsights:
    def test_classification(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        insights = business_decision_service.get_prediction_insights(dataset_id, model_id)
        assert insights["problem_type"] == "classification"
        assert "distribution" in insights
        assert insights["total"] == 100

    def test_regression(self, reg_dataset_id):
        dataset_id, model_id = reg_dataset_id
        insights = business_decision_service.get_prediction_insights(dataset_id, model_id)
        assert insights["problem_type"] == "regression"
        assert "mean" in insights
        assert "std" in insights
        assert insights["total"] == 100

    def test_no_model(self, clf_dataset_id):
        dataset_id, _, _ = clf_dataset_id
        result = business_decision_service.get_prediction_insights(dataset_id, "nonexistent_model")
        assert result["status"] == "no_model"


class TestGetRiskSummary:
    def test_classification_risk(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        risk = business_decision_service.get_risk_summary(dataset_id, model_id, sample_count=20)
        assert risk["total"] == 20
        assert all(level in risk["counts"] for level in ["LOW", "MEDIUM", "HIGH", "CRITICAL"])
        assert risk["high_risk_pct"] >= 0

    def test_regression_risk(self, reg_dataset_id):
        dataset_id, model_id = reg_dataset_id
        risk = business_decision_service.get_risk_summary(dataset_id, model_id, sample_count=10)
        assert risk["total"] == 10

    def test_missing_data(self):
        risk = business_decision_service.get_risk_summary("none", "none")
        assert risk["total"] == 0


class TestGetTopDrivers:
    def test_classification(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        drivers = business_decision_service.get_top_drivers(dataset_id, model_id)
        assert len(drivers) > 0
        assert "feature" in drivers[0]
        assert "importance" in drivers[0]

    def test_regression(self, reg_dataset_id):
        dataset_id, model_id = reg_dataset_id
        drivers = business_decision_service.get_top_drivers(dataset_id, model_id)
        assert len(drivers) > 0

    def test_no_model(self):
        drivers = business_decision_service.get_top_drivers("none", "none")
        assert drivers == []


class TestGetRecommendationsSummary:
    def test_classification(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        recs = business_decision_service.get_recommendations_summary(dataset_id, model_id)
        assert isinstance(recs, list)

    def test_missing_data(self):
        recs = business_decision_service.get_recommendations_summary("none", "none")
        assert recs == []


class TestGetBusinessDecision:
    def test_full_decision(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        decision = business_decision_service.get_business_decision(dataset_id, model_id)
        assert "overview" in decision
        assert "data_health" in decision
        assert "model_performance" in decision
        assert "prediction_insights" in decision
        assert "risk_summary" in decision
        assert "top_drivers" in decision
        assert "recommendations" in decision
        assert "decision" in decision
        assert decision["decision"]["status"] in [
            "POSITIVE", "CAUTION", "ATTENTION_REQUIRED", "CRITICAL", "INSUFFICIENT_DATA"
        ]
        assert isinstance(decision["decision"]["rationale"], str)

    def test_no_model(self, clf_dataset_id):
        dataset_id, _, _ = clf_dataset_id
        decision = business_decision_service.get_business_decision(dataset_id)
        assert decision["overview"]["dataset_name"] == "test_clf_biz"
        assert decision["prediction_insights"] == {}

    def test_missing_dataset(self):
        with pytest.raises(ValueError, match="not found"):
            business_decision_service.get_business_decision("nonexistent")


class TestGetExecutiveSummary:
    def test_executive_summary(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        exec_sum = business_decision_service.get_executive_summary(dataset_id, model_id)
        assert "headline" in exec_sum
        assert "summary" in exec_sum
        assert "key_findings" in exec_sum
        assert isinstance(exec_sum["key_findings"], list)
        assert exec_sum["decision_status"] in [
            "POSITIVE", "CAUTION", "ATTENTION_REQUIRED", "CRITICAL", "INSUFFICIENT_DATA"
        ]


# ------------------------------------------------------------------
# Report Service Tests
# ------------------------------------------------------------------

class TestReportService:
    def test_generate_json_report(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        report = report_service.generate_json_report(dataset_id, model_id)
        assert report["report_type"] == "business_intelligence"
        assert report["dataset_id"] == dataset_id
        assert "executive_summary" in report
        assert "decision" in report
        assert "generated_at" in report

    def test_generate_pdf_report(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        filepath = report_service.generate_pdf_report(dataset_id, model_id)
        assert os.path.exists(filepath)
        assert filepath.endswith(".pdf")
        size = os.path.getsize(filepath)
        assert size > 100
        os.remove(filepath)

    def test_get_report_path_no_report(self):
        result = report_service.get_report_path("nonexistent_dataset")
        assert result is None

    def test_get_report_path_after_generate(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        filepath = report_service.generate_pdf_report(dataset_id, model_id)
        found = report_service.get_report_path(dataset_id)
        assert found is not None
        assert found == filepath
        os.remove(filepath)


# ------------------------------------------------------------------
# Business Dashboard API Tests
# ------------------------------------------------------------------

class TestBusinessDashboardAPI:
    def _client(self):
        from fastapi.testclient import TestClient
        from backend.main import app
        mock_session = MagicMock(spec=Session)
        app.dependency_overrides[get_db] = lambda: mock_session
        client = TestClient(app)
        return client

    def test_get_overview(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        client = self._client()
        resp = client.get(f"/api/business-dashboard/overview/{dataset_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["dataset_name"] == "test_clf_biz"
        assert data["rows"] == 100

    def test_get_overview_not_found(self):
        client = self._client()
        resp = client.get("/api/business-dashboard/overview/nonexistent")
        assert resp.status_code == 404

    def test_get_health(self, clf_dataset_id):
        dataset_id, _, _ = clf_dataset_id
        client = self._client()
        resp = client.get(f"/api/business-dashboard/health/{dataset_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert "health_score" in data

    def test_get_model_performance(self, clf_dataset_id):
        dataset_id, _, _ = clf_dataset_id
        client = self._client()
        resp = client.get(f"/api/business-dashboard/models/{dataset_id}")
        assert resp.status_code == 200

    def test_get_prediction_insights(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        client = self._client()
        resp = client.get(f"/api/business-dashboard/predictions/{dataset_id}/{model_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["problem_type"] == "classification"

    def test_get_risk_summary(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        client = self._client()
        resp = client.get(f"/api/business-dashboard/risk/{dataset_id}/{model_id}?sample_count=10")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 10

    def test_get_top_drivers(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        client = self._client()
        resp = client.get(f"/api/business-dashboard/drivers/{dataset_id}/{model_id}")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_get_recommendations(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        client = self._client()
        resp = client.get(f"/api/business-dashboard/recommendations/{dataset_id}/{model_id}")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_get_business_decision(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        client = self._client()
        resp = client.get(f"/api/business-dashboard/decision/{dataset_id}?model_id={model_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert "decision" in data
        assert "overview" in data

    def test_get_executive_summary(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        client = self._client()
        resp = client.get(f"/api/business-dashboard/executive/{dataset_id}?model_id={model_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert "headline" in data

    def test_get_decision_status(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        client = self._client()
        resp = client.get(f"/api/business-dashboard/status/{dataset_id}?model_id={model_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert "status" in data


# ------------------------------------------------------------------
# Reports API Tests
# ------------------------------------------------------------------

class TestReportsAPI:
    def _client(self):
        from fastapi.testclient import TestClient
        from backend.main import app
        mock_session = MagicMock(spec=Session)
        app.dependency_overrides[get_db] = lambda: mock_session
        client = TestClient(app)
        return client

    def test_generate_json_report(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        client = self._client()
        resp = client.get(f"/api/reports/json/{dataset_id}?model_id={model_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["report_type"] == "business_intelligence"

    def test_generate_pdf_report(self, clf_dataset_id):
        dataset_id, model_id, _ = clf_dataset_id
        client = self._client()
        resp = client.get(f"/api/reports/pdf/{dataset_id}?model_id={model_id}", follow_redirects=True)
        assert resp.status_code == 200
        ct = resp.headers.get("content-type", "")
        assert "pdf" in ct or "octet-stream" in ct

    def test_get_latest_report_not_found(self):
        client = self._client()
        resp = client.get("/api/reports/latest/nonexistent")
        assert resp.status_code == 404
