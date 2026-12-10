"""
Phase 1B tests — Compare Models (Arena) UX.

Frontend logic is tested deterministically by loading the exact shipped
script (frontend/js/arena_logic.js) in Node — no new test framework.
Backend additions are tested through FastAPI's TestClient with a mocked DB.
"""

import json
import shutil
import subprocess
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pandas as pd
import pytest
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.main import app
from backend.stores import datasets

ROOT = Path(__file__).resolve().parents[1]
ARENA_LOGIC = ROOT / "frontend" / "js" / "arena_logic.js"
ARENA_PAGE = ROOT / "frontend" / "js" / "pages" / "arena.js"
INDEX_HTML = ROOT / "frontend" / "index.html"
NODE = shutil.which("node")

requires_node = pytest.mark.skipif(NODE is None, reason="node executable not available")


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def run_js(expr: str):
    """Evaluate a JS expression with frontend/js/arena_logic.js loaded as `m`."""
    code = (
        f"const m = require({json.dumps(str(ARENA_LOGIC))}); "
        f"process.stdout.write(JSON.stringify({expr}));"
    )
    out = subprocess.run(
        [NODE, "-e", code],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(ROOT),
        timeout=30,
    )
    assert out.returncode == 0, f"node failed: {out.stderr}"
    return json.loads(out.stdout)


@pytest.fixture
def client():
    """TestClient with DB dependency mocked out (pattern from test_block5_business)."""
    from fastapi.testclient import TestClient

    mock_session = MagicMock(spec=Session)
    # DB lookups (e.g. dataset_service.get_df's restart-recovery fallback)
    # must see "not found" by default, not an auto-generated truthy Mock.
    mock_session.query.return_value.filter.return_value.first.return_value = None
    app.dependency_overrides[get_db] = lambda: mock_session
    yield TestClient(app)
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def clf_dataset():
    """In-memory classification fixture (test-only; never persisted)."""
    from sklearn.datasets import make_classification

    X, y = make_classification(
        n_samples=120, n_features=6, n_informative=4, random_state=42
    )
    df = pd.DataFrame(X, columns=[f"f{i}" for i in range(6)])
    df["churn"] = y
    datasets["p1b_clf"] = {"df": df, "name": "churn_fixture.csv"}
    yield "p1b_clf"
    datasets.pop("p1b_clf", None)


@pytest.fixture
def reg_dataset():
    """In-memory regression fixture (test-only; never persisted)."""
    from sklearn.datasets import make_regression

    X, y = make_regression(n_samples=120, n_features=4, noise=0.5, random_state=42)
    df = pd.DataFrame(X, columns=[f"x{i}" for i in range(4)])
    df["price"] = y
    datasets["p1b_reg"] = {"df": df, "name": "prices_fixture.csv"}
    yield "p1b_reg"
    datasets.pop("p1b_reg", None)


def _winner_results(top_model: str) -> list:
    """Synthetic result list where `top_model` has the best accuracy."""
    def res(model_type, model_name, acc):
        return {
            "model_type": model_type,
            "model_name": model_name,
            "model_id": "m_" + model_type,
            "metrics": {
                "accuracy": acc, "precision": acc, "recall": acc,
                "f1": acc, "auc_roc": acc, "training_time": 0.5,
            },
        }
    others = [
        res("logistic_regression", "Logistic Regression", 0.80),
        res("decision_tree", "Decision Tree", 0.75),
    ]
    winner = res(top_model, top_model.replace("_", " ").title(), 0.95)
    # backend order: best first; shuffle to prove order isn't trusted blindly
    return [others[0], winner, others[1]]


# ------------------------------------------------------------------
# Frontend logic — metric formatting & directions (§8, §9, §10)
# ------------------------------------------------------------------

@requires_node
class TestMetricFormatting:
    def test_classification_metrics_as_percent(self):
        assert run_js("m.arenaFormatMetric('accuracy', 0.9131)") == "91.3%"
        assert run_js("m.arenaFormatMetric('precision', 0.5)") == "50.0%"
        assert run_js("m.arenaFormatMetric('f1', 1)") == "100.0%"

    def test_regression_metrics_are_decimal_not_percent(self):
        for key in ("mae", "mse", "rmse", "r2"):
            formatted = run_js(f"m.arenaFormatMetric('{key}', 0.87654)")
            assert "%" not in formatted, f"{key} must not be a percentage"
            assert formatted == "0.8765"

    def test_missing_value_is_dash(self):
        assert run_js("m.arenaFormatMetric('accuracy', null)") == "—"
        assert run_js("m.arenaFormatMetric('r2', undefined)") == "—"

    def test_directions(self):
        assert run_js("m.arenaMetricDirection('accuracy')") == "higher"
        assert run_js("m.arenaMetricDirection('f1')") == "higher"
        assert run_js("m.arenaMetricDirection('mae')") == "lower"
        assert run_js("m.arenaMetricDirection('rmse')") == "lower"
        assert run_js("m.arenaMetricDirection('r2')") == "higher"

    def test_direction_text(self):
        assert run_js("m.arenaDirectionText('mae')") == "Lower is better"
        assert run_js("m.arenaDirectionText('accuracy')") == "Higher is better"

    def test_primary_metric_matches_backend_defaults(self):
        assert run_js("m.arenaPrimaryMetric('classification')") == "accuracy"
        assert run_js("m.arenaPrimaryMetric('regression')") == "r2"

    def test_ranking_note(self):
        note = run_js("m.arenaRankingNote('accuracy')")
        assert "ranked using Accuracy" in note


# ------------------------------------------------------------------
# Frontend logic — metric sets per problem type (§7, §8)
# ------------------------------------------------------------------

@requires_node
class TestMetricKeys:
    def test_classification_excludes_regression_metrics(self):
        keys = run_js("m.arenaMetricKeys('classification', [])")
        assert keys == ["accuracy", "precision", "recall", "f1"]

    def test_regression_excludes_classification_metrics(self):
        keys = run_js("m.arenaMetricKeys('regression', [])")
        assert keys == ["mae", "mse", "rmse", "r2"]
        for banned in ("accuracy", "precision", "recall", "f1"):
            assert banned not in keys

    def test_auc_shown_only_when_backend_returns_it(self):
        without = run_js("m.arenaMetricKeys('classification', [{metrics:{accuracy:0.9}}])")
        assert "auc_roc" not in without
        with_auc = run_js(
            "m.arenaMetricKeys('classification', [{metrics:{accuracy:0.9, auc_roc:0.95}}])"
        )
        assert "auc_roc" in with_auc


# ------------------------------------------------------------------
# Frontend logic — winner selection & explanation (§11, §12, §14)
# ------------------------------------------------------------------

@requires_node
class TestWinnerSelection:
    def test_winner_follows_actual_top_model_not_random_forest(self):
        for top in ("random_forest", "xgboost", "logistic_regression"):
            expr = (
                "m.arenaBuildWinnerView("
                + json.dumps(_winner_results(top))
                + ", 'classification').winner.model_type"
            )
            assert run_js(expr) == top

    def test_explanation_uses_actual_metric_and_value(self):
        expr = (
            "m.arenaBuildWinnerView("
            + json.dumps(_winner_results("xgboost"))
            + ", 'classification')"
        )
        view = run_js(expr)
        assert view["primaryMetric"] == "accuracy"
        assert view["formattedValue"] == "95.0%"
        assert "highest Accuracy (95.0%)" in view["explanation"]
        assert "among the 3 classification models tested" in view["explanation"]
        assert view["summary"] == "Highest Accuracy among the 3 tested classification models."
        assert "Best among tested models on this dataset using Accuracy." == view["statement"]

    def test_regression_explanation_uses_r2(self):
        results = [
            {"model_type": "linear_regression", "model_name": "Linear Regression",
             "metrics": {"r2": 0.87, "mae": 1.2, "rmse": 1.5, "mse": 2.2}},
            {"model_type": "random_forest", "model_name": "Random Forest",
             "metrics": {"r2": 0.62, "mae": 2.1, "rmse": 2.9, "mse": 8.4}},
        ]
        expr = "m.arenaBuildWinnerView(" + json.dumps(results) + ", 'regression')"
        view = run_js(expr)
        assert view["winner"]["model_type"] == "linear_regression"
        assert view["primaryMetric"] == "r2"
        assert "highest R² (0.8700)" in view["explanation"]
        assert "regression models tested" in view["explanation"]

    def test_tie_is_reported_not_broken_arbitrarily(self):
        results = [
            {"model_type": "xgboost", "model_name": "XGBoost",
             "metrics": {"accuracy": 0.91, "f1": 0.91}},
            {"model_type": "random_forest", "model_name": "Random Forest",
             "metrics": {"accuracy": 0.91, "f1": 0.91}},
            {"model_type": "decision_tree", "model_name": "Decision Tree",
             "metrics": {"accuracy": 0.70, "f1": 0.70}},
        ]
        expr = "m.arenaBuildWinnerView(" + json.dumps(results) + ", 'classification')"
        view = run_js(expr)
        assert view["isTie"] is True
        assert view["tiedModels"] == ["XGBoost", "Random Forest"]
        assert view["explanation"].startswith("Two models achieved the same best Accuracy of 91.0%")

    def test_all_models_failed_yields_no_winner(self):
        results = [
            {"model_type": "naive_bayes", "model_name": "naive_bayes", "error": "ValueError: bad"},
            {"model_type": "knn", "model_name": "knn", "error": "ValueError: worse"},
        ]
        expr = "m.arenaBuildWinnerView(" + json.dumps(results) + ", 'classification')"
        view = run_js(expr)
        assert view["winner"] is None
        assert view["modelsCompared"] == 0


# ------------------------------------------------------------------
# Frontend logic — comparison table (§13, §20)
# ------------------------------------------------------------------

@requires_node
class TestComparisonTable:
    def test_best_marker_follows_actual_winner(self):
        for top in ("random_forest", "xgboost"):
            expr = "m.arenaBuildTable(" + json.dumps(_winner_results(top)) + ", 'classification', {})"
            table = run_js(expr)
            best_rows = [r for r in table["rows"] if r["isBest"]]
            assert len(best_rows) == 1
            assert top.replace("_", " ").title() in best_rows[0]["name"] or top in best_rows[0]["name"]

    def test_error_rows_are_friendly_and_not_best(self):
        results = [
            {"model_type": "linear_regression", "model_name": "Linear Regression",
             "metrics": {"r2": 0.5, "mae": 1.0, "rmse": 1.2, "mse": 1.5}},
            {"model_type": "naive_bayes", "model_name": "naive_bayes",
             "error": "ValueError: could not convert string to float: 'abc'"},
        ]
        expr = "m.arenaBuildTable(" + json.dumps(results) + ", 'regression', {})"
        table = run_js(expr)
        failed = [r for r in table["rows"] if r["failed"]]
        assert len(failed) == 1
        assert "could not convert" not in failed[0]["errorText"]
        assert failed[0]["isBest"] is False
        assert failed[0]["cells"] == {k: None for k in ("mae", "mse", "rmse", "r2")}

    def test_regression_table_has_no_classification_metrics(self):
        results = [
            {"model_type": "linear_regression", "model_name": "Linear Regression",
             "metrics": {"r2": 0.5, "mae": 1.0, "rmse": 1.2, "mse": 1.5}},
        ]
        expr = "m.arenaBuildTable(" + json.dumps(results) + ", 'regression', {})"
        table = run_js(expr)
        assert table["keys"] == ["mae", "mse", "rmse", "r2"]


# ------------------------------------------------------------------
# Frontend logic — friendly errors, explanations, escaping (§18, §3, §24)
# ------------------------------------------------------------------

@requires_node
class TestFriendlyText:
    def test_api_error_masking(self):
        technicals = [
            "HTTP 500",
            "ValueError: could not convert string to float",
            "Traceback (most recent call last)",
            "Internal Server Error",
        ]
        for msg in technicals:
            friendly = run_js(f"m.arenaFriendlyApiError({json.dumps(msg)})")
            assert "Model training failed" in friendly
            assert msg not in friendly or msg == "Internal Server Error" and "Model training" in friendly

    def test_friendly_detail_passes_through(self):
        assert run_js("m.arenaFriendlyApiError('Dataset not found')") == "Dataset not found"

    def test_problem_type_explanations(self):
        clf = run_js("m.arenaProblemExplanation('classification')")
        reg = run_js("m.arenaProblemExplanation('regression')")
        assert "category" in clf
        assert "numerical value" in reg

    def test_glossary_covers_displayed_metrics_only(self):
        clf_terms = [g["term"] for g in run_js("m.arenaGlossary('classification')")]
        reg_terms = [g["term"] for g in run_js("m.arenaGlossary('regression')")]
        assert "Accuracy" in clf_terms and "F1" in clf_terms and "AUC" in clf_terms
        assert "MAE" not in clf_terms and "R²" not in clf_terms
        assert "R²" in reg_terms and "RMSE" in reg_terms
        assert "Accuracy" not in reg_terms and "Precision" not in reg_terms

    def test_escape(self):
        assert run_js('m.arenaEscape(\'<script>"x"</script>\')') == "&lt;script&gt;&quot;x&quot;&lt;/script&gt;"


# ------------------------------------------------------------------
# Source-level checks — static RF recommendation & game language (§1, §2)
# ------------------------------------------------------------------

class TestArenaSource:
    def test_no_static_recommended_or_game_language(self):
        for path in (ARENA_PAGE, INDEX_HTML):
            source = path.read_text(encoding="utf-8").lower()
            for banned in ("recommended", "battle", "champion", "crown", "defeat", "fighter", "combat"):
                assert banned not in source, f"'{banned}' must not appear in {path.name}"

    def test_page_heading_and_required_sections(self):
        source = ARENA_PAGE.read_text(encoding="utf-8")
        logic = ARENA_LOGIC.read_text(encoding="utf-8")
        assert "Compare Models" in source
        assert "Why was this model selected?" in source
        assert "Best among tested models on this dataset" in logic
        assert "Why compare multiple models?" in source
        assert "Detected problem" in source
        assert "Not determined" in source
        assert "Suggested target" in source
        assert "This is the value the model will learn to predict." in source

    def test_empty_states_present(self):
        source = ARENA_PAGE.read_text(encoding="utf-8")
        assert "Load a dataset first to compare machine-learning models." in source
        assert "No model results yet." in source

    def test_no_fake_progress_and_training_state(self):
        source = ARENA_PAGE.read_text(encoding="utf-8")
        assert "Training models…" in source
        assert "Training ${arenaSelectedModels.size} models" in source
        assert "btn.disabled = true" in source

    def test_active_model_state_preserved(self):
        source = ARENA_PAGE.read_text(encoding="utf-8")
        assert "AppState.activeModelId" in source
        assert "AppState.activeModelName" in source
        assert "AppState.activeModelType" in source
        assert "navigateTo('copilot')" in source

    def test_logic_script_is_loaded_before_page(self):
        source = INDEX_HTML.read_text(encoding="utf-8")
        logic_at = source.find("arena_logic.js")
        page_at = source.find("pages/arena.js")
        assert logic_at != -1 and page_at != -1 and logic_at < page_at


# ------------------------------------------------------------------
# Backend API — /available, /detect, /compare contract (§4, §6, §7, §25)
# ------------------------------------------------------------------

class TestModelsApi:
    def test_available_classification_models(self, client):
        resp = client.get("/api/models/available?problem_type=classification")
        assert resp.status_code == 200
        data = resp.json()
        ids = [m["id"] for m in data["models"]]
        assert "logistic_regression" in ids
        assert "random_forest" in ids
        assert "linear_regression" not in ids
        assert "ridge" not in ids
        for m in data["models"]:
            assert m["name"] and m["description"]

    def test_available_regression_models(self, client):
        resp = client.get("/api/models/available?problem_type=regression")
        assert resp.status_code == 200
        ids = [m["id"] for m in resp.json()["models"]]
        assert "linear_regression" in ids
        assert "random_forest" in ids
        assert "naive_bayes" not in ids
        assert "svm" not in ids
        assert "logistic_regression" not in ids

    def test_available_rejects_unknown_problem_type(self, client):
        resp = client.get("/api/models/available?problem_type=clustering")
        assert resp.status_code == 400

    def test_detect_classification_target(self, client, clf_dataset):
        resp = client.get(f"/api/models/detect?dataset_id={clf_dataset}&target_column=churn")
        assert resp.status_code == 200
        data = resp.json()
        assert data["problem_type"] == "classification"
        assert data["target"] == "churn"

    def test_detect_regression_target(self, client, reg_dataset):
        resp = client.get(f"/api/models/detect?dataset_id={reg_dataset}&target_column=price")
        assert resp.status_code == 200
        data = resp.json()
        assert data["problem_type"] == "regression"
        assert data["target"] == "price"

    def test_detect_without_target_suggests_one(self, client, clf_dataset):
        resp = client.get(f"/api/models/detect?dataset_id={clf_dataset}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["target"] in ("f0", "f1", "f2", "f3", "f4", "f5", "churn")
        assert data["problem_type"] in ("classification", "regression")

    def test_detect_unknown_dataset_404(self, client):
        resp = client.get("/api/models/detect?dataset_id=nope")
        assert resp.status_code == 404

    def test_detect_invalid_target_400(self, client, clf_dataset):
        resp = client.get(f"/api/models/detect?dataset_id={clf_dataset}&target_column=missing")
        assert resp.status_code == 400

    def test_compare_unknown_dataset_404(self, client):
        resp = client.post("/api/models/compare", json={
            "dataset_id": "missing", "target_column": "y", "model_types": ["random_forest"],
        })
        assert resp.status_code == 404

    def test_compare_classification_contract_and_ranking(self, client, clf_dataset):
        resp = client.post("/api/models/compare", json={
            "dataset_id": clf_dataset,
            "target_column": "churn",
            "model_types": ["logistic_regression", "decision_tree", "random_forest"],
            "problem_type": "classification",
        })
        assert resp.status_code == 200
        data = resp.json()

        # §25 descriptive metadata
        assert data["problem_type"] == "classification"
        assert data["target_column"] == "churn"
        assert data["primary_metric"] == "accuracy"
        assert data["primary_metric_direction"] == "higher"
        assert data["models_compared"] == 3
        assert data["models_tested"] == 3

        results = data["results"]
        accs = [r["metrics"]["accuracy"] for r in results]
        assert results[0]["metrics"]["accuracy"] == max(accs)  # backend winner = argmax
        for r in results:
            for key in ("accuracy", "precision", "recall", "f1"):
                assert key in r["metrics"]
            for key in ("mae", "rmse", "r2"):
                assert key not in r["metrics"]

    def test_compare_regression_contract_and_ranking(self, client, reg_dataset):
        resp = client.post("/api/models/compare", json={
            "dataset_id": reg_dataset,
            "target_column": "price",
            "model_types": ["linear_regression", "random_forest"],
            "problem_type": "regression",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["primary_metric"] == "r2"
        assert data["problem_type"] == "regression"

        results = data["results"]
        r2s = [r["metrics"]["r2"] for r in results]
        assert results[0]["metrics"]["r2"] == max(r2s)
        for r in results:
            for key in ("mae", "mse", "rmse", "r2"):
                assert key in r["metrics"]
            for key in ("accuracy", "precision", "recall", "f1"):
                assert key not in r["metrics"]

    def test_compare_mixed_valid_invalid_models_degrades_gracefully(self, client, reg_dataset):
        """A classification-only model in a regression run must not 500 the endpoint."""
        resp = client.post("/api/models/compare", json={
            "dataset_id": reg_dataset,
            "target_column": "price",
            "model_types": ["naive_bayes", "linear_regression"],
            "problem_type": "regression",
        })
        assert resp.status_code == 200
        data = resp.json()
        failed = [r for r in data["results"] if r.get("error")]
        succeeded = [r for r in data["results"] if not r.get("error")]
        assert len(failed) == 1
        assert len(succeeded) == 1
        assert data["models_compared"] == 1

    def test_backend_winner_flows_into_frontend_explanation(self, client, clf_dataset, requires_node=None):
        """End-to-end: real API results → shipped arena_logic winner explanation."""
        if NODE is None:
            pytest.skip("node executable not available")
        resp = client.post("/api/models/compare", json={
            "dataset_id": clf_dataset,
            "target_column": "churn",
            "model_types": ["logistic_regression", "decision_tree", "random_forest", "knn"],
            "problem_type": "classification",
        })
        assert resp.status_code == 200
        data = resp.json()

        expr = (
            "m.arenaBuildWinnerView("
            + json.dumps(data["results"])
            + f", 'classification', {json.dumps(data['primary_metric'])})"
        )
        view = run_js(expr)
        backend_top = data["results"][0]
        assert view["winner"]["model_type"] == backend_top["model_type"]
        expected = run_js(
            f"m.arenaFormatMetric('accuracy', {backend_top['metrics']['accuracy']})"
        )
        assert view["formattedValue"] == expected
        assert expected in view["explanation"]
        if view["isTie"]:
            assert view["explanation"].startswith(
                ("Two models achieved", f"{len(view['tiedModels'])} models achieved")
            )
        else:
            assert view["explanation"].startswith(view["winner"]["model_name"])
