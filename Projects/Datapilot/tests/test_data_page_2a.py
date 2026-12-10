"""
Phase 2A tests — Data Explorer workspace (Overview / Quality / Profiling / EDA / Actions).

Backend endpoints are exercised through FastAPI's TestClient with a mocked DB.
Frontend logic is tested by loading the exact shipped script
(frontend/js/pages/data.js) in Node — no new test framework.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.main import app
from backend.stores import datasets

ROOT = Path(__file__).resolve().parents[1]
DATA_PAGE = ROOT / "frontend" / "js" / "pages" / "data.js"
API_JS = ROOT / "frontend" / "js" / "api.js"
UTILS_JS = ROOT / "frontend" / "js" / "utils.js"
INDEX_HTML = ROOT / "frontend" / "index.html"
NODE = shutil.which("node")

requires_node = pytest.mark.skipif(NODE is None, reason="node executable not available")


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def run_js(expr: str):
    """Evaluate a JS expression with frontend/js/pages/data.js loaded as `m`."""
    code = (
        f"const m = require({json.dumps(str(DATA_PAGE))}); "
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
    """TestClient with DB dependency mocked out (pattern from test_arena_phase1b)."""
    from fastapi.testclient import TestClient

    mock_session = MagicMock(spec=Session)
    # DB lookups find no record → unknown ids exercise the 404 path.
    mock_session.query.return_value.filter.return_value.first.return_value = None
    app.dependency_overrides[get_db] = lambda: mock_session
    yield TestClient(app)
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def messy_dataset(messy_df):
    """Messy in-memory dataset (uses the shared conftest fixture; never persisted)."""
    datasets["p2a_messy"] = {"id": "p2a_messy", "name": "messy.csv", "df": messy_df}
    yield "p2a_messy"
    datasets.pop("p2a_messy", None)


@pytest.fixture
def empty_dataset():
    """Empty in-memory dataset (0 rows × 0 cols; never persisted)."""
    datasets["p2a_empty"] = {"id": "p2a_empty", "name": "empty.csv", "df": pd.DataFrame()}
    yield "p2a_empty"
    datasets.pop("p2a_empty", None)


# ------------------------------------------------------------------
# Backend API — existing endpoints the Data page now exposes
# ------------------------------------------------------------------

class TestDataEndpoints:
    def test_samples_list_structure(self, client):
        resp = client.get("/api/data/samples")
        assert resp.status_code == 200
        samples = resp.json()["datasets"]
        assert len(samples) >= 1
        for s in samples:
            assert s["name"] and s["title"] and s["description"]
            assert s["task"] in ("Classification", "Regression")

    def test_preview_structure(self, client, messy_dataset):
        resp = client.get(f"/api/data/{messy_dataset}/preview?rows=5")
        assert resp.status_code == 200
        data = resp.json()
        assert data["columns"] == ["age", "salary", "city", "constant", "high_card"]
        assert len(data["data"]) == 5
        assert data["total_rows"] == 110

    def test_preview_unknown_404(self, client):
        assert client.get("/api/data/nope/preview").status_code == 404


class TestQualityApi:
    def test_quality_structure(self, client, messy_dataset):
        resp = client.post(f"/api/quality/dataset/{messy_dataset}")
        assert resp.status_code == 200
        d = resp.json()

        # §Section 5: a real backend score — not fabricated in the UI.
        assert isinstance(d["health_score"], int)
        assert 0 <= d["health_score"] <= 100
        assert d["health_score"] < 100  # messy fixture has issues

        assert d["rows"] == 110 and d["columns"] == 5
        assert d["missing"]["total"] >= 10
        assert 0 < d["missing"]["percentage"] < 100
        assert d["duplicates"]["count"] == 10
        assert any(c["missing"] > 0 for c in d["missing"]["per_column"])
        assert "constant" in d["constant_columns"]
        assert "high_card" in d["high_cardinality_columns"]
        assert isinstance(d["outliers"], dict)
        assert isinstance(d["type_inconsistencies"], list)
        assert d["name"] == "messy.csv"

        # §Section 2: every issue is typed and severity-tagged.
        assert d["issues"], "messy fixture must produce at least one issue"
        for issue in d["issues"]:
            assert issue["type"] and issue["severity"] in ("critical", "warning", "info")
            assert issue["message"]

    def test_quality_unknown_404(self, client):
        assert client.post("/api/quality/dataset/nope").status_code == 404

    def test_quality_empty_dataset(self, client, empty_dataset):
        d = client.post(f"/api/quality/dataset/{empty_dataset}").json()
        assert d["health_score"] == 0
        assert any(i["type"] == "empty_dataset" for i in d["issues"])


class TestProfilingApi:
    def test_profile_structure(self, client, messy_dataset):
        resp = client.post(f"/api/profiling/dataset/{messy_dataset}")
        assert resp.status_code == 200
        d = resp.json()

        ov = d["overview"]
        assert ov["rows"] == 110 and ov["columns"] == 5
        assert ov["numeric_columns"] == 2 and ov["categorical_columns"] == 3
        assert ov["missing_values"] >= 10
        assert ov["duplicate_rows"] == 10
        assert "memory_usage_mb" in ov

        assert len(d["columns"]) == 5
        for col in d["columns"]:
            for key in ("name", "dtype", "missing", "missing_pct", "unique", "is_numeric"):
                assert key in col

        numeric = [c for c in d["columns"] if c["is_numeric"]]
        assert len(numeric) == 2
        for col in numeric:
            for key in ("mean", "median", "min", "max", "std"):
                assert key in col

        categorical = [c for c in d["columns"] if not c["is_numeric"]]
        assert categorical, "categorical columns must expose top_values"
        for col in categorical:
            assert isinstance(col["top_values"], dict)

    def test_profile_unknown_404(self, client):
        assert client.post("/api/profiling/dataset/nope").status_code == 404

    def test_profile_empty_dataset(self, client, empty_dataset):
        d = client.post(f"/api/profiling/dataset/{empty_dataset}").json()
        assert d["overview"]["rows"] == 0
        assert d["columns"] == []


class TestValidationApi:
    def test_validation_structure(self, client, messy_dataset):
        resp = client.post(f"/api/validation/dataset/{messy_dataset}")
        assert resp.status_code == 200
        d = resp.json()
        assert d["valid"] is True
        assert d["errors"] == [] and isinstance(d["warnings"], list)
        assert [s["name"] for s in d["schema"]] == [
            "age", "salary", "city", "constant", "high_card"
        ]
        for s in d["schema"]:
            for key in ("name", "dtype", "unique", "missing", "is_numeric"):
                assert key in s

    def test_validation_unknown_404(self, client):
        assert client.post("/api/validation/dataset/nope").status_code == 404

    def test_validation_empty_dataset_invalid(self, client, empty_dataset):
        d = client.post(f"/api/validation/dataset/{empty_dataset}").json()
        assert d["valid"] is False
        assert d["errors"], "empty dataset must report a validation error"


class TestEdaEndpoint:
    def test_eda_structure(self, client, messy_dataset):
        resp = client.get(f"/api/data/{messy_dataset}/eda")
        assert resp.status_code == 200
        d = resp.json()
        for key in ("overview", "columns", "distributions", "correlations", "missing_matrix", "outliers"):
            assert key in d
        assert len(d["columns"]) == 5
        assert sum(d["missing_matrix"]["counts"]) >= 10
        assert isinstance(d["distributions"], dict)
        assert isinstance(d["outliers"], dict)

    def test_eda_unknown_404(self, client):
        assert client.get("/api/data/nope/eda").status_code == 404


class TestTargetSuggestionApi:
    """§Section 6 — the target suggestion the Data page shows comes from Phase 1B's detect."""

    def test_detect_with_target(self, client, messy_dataset):
        resp = client.get(f"/api/models/detect?dataset_id={messy_dataset}&target_column=city")
        assert resp.status_code == 200
        d = resp.json()
        assert d["problem_type"] == "classification"
        assert d["target"] == "city"

    def test_detect_auto_suggests_target(self, client, messy_dataset):
        resp = client.get(f"/api/models/detect?dataset_id={messy_dataset}")
        assert resp.status_code == 200
        d = resp.json()
        assert d["target"] in ["age", "salary", "city", "constant", "high_card"]
        assert d["problem_type"] in ("classification", "regression")

    def test_detect_unknown_404(self, client):
        assert client.get("/api/models/detect?dataset_id=nope").status_code == 404


# ------------------------------------------------------------------
# Frontend logic — shipped data.js loaded in Node
# ------------------------------------------------------------------

@requires_node
class TestFrontendLogic:
    def test_exports_pure_helpers(self):
        for name in ("buildQualityCards", "buildDataOverview", "dataPageError", "dataNum"):
            assert run_js(f"typeof m.{name}") == "function"

    @staticmethod
    def _messy_quality():
        return {
            "health_score": 64,
            "rows": 110,
            "columns": 5,
            "missing": {
                "total": 11,
                "percentage": 2.0,
                "per_column": [
                    {"name": "age", "missing": 11, "missing_pct": 10.0},
                    {"name": "other", "missing": 2, "missing_pct": 1.82},
                ],
            },
            "duplicates": {"count": 10, "percentage": 9.09},
            "constant_columns": ["constant"],
            "high_cardinality_columns": ["high_card"],
            "outliers": {"salary": {"count": 1, "percentage": 0.91}},
            "type_inconsistencies": [],
            "issues": [
                {"type": "low_missing", "severity": "info", "message": "Dataset is 2.0% missing"},
                {"type": "high_duplicates", "severity": "warning", "message": "10 duplicate rows (9.09%)"},
                {"type": "constant_columns", "severity": "warning", "message": "Constant columns: ['constant']"},
                {"type": "high_cardinality", "severity": "info", "message": "High cardinality columns: ['high_card']"},
                {"type": "outliers", "severity": "info", "message": "1 total outliers across numeric columns"},
            ],
        }

    def test_quality_cards_from_backend_issues(self):
        cards = run_js(f"m.buildQualityCards({json.dumps(self._messy_quality())})")
        ids = [c["id"] for c in cards]
        assert ids == ["missing", "duplicates", "outliers", "constant", "cardinality"]

        for c in cards:
            # §Section 2: every card answers WHAT + WHY with a backend severity.
            assert c["what"] and c["why"]
            assert c["severity"] in ("critical", "warning", "info")
            assert c["title"]

        # Missing card: how-much detail + action to the existing Pipeline page.
        missing = cards[0]
        assert "11 cells" in missing["what"]
        assert missing["detail"] and "age: 11 (10%)" in missing["detail"]
        assert missing["action"] == {"label": "Clean Data", "page": "pipeline"}

        # Constant / high-cardinality have no matching Pipeline step → no dead button.
        assert cards[3]["action"] is None
        assert cards[4]["action"] is None

        # Severities come from the backend payload.
        assert cards[1]["severity"] == "warning"
        assert cards[0]["severity"] == "info"

    def test_quality_cards_clean_dataset(self):
        clean = {
            "health_score": 100,
            "issues": [],
            "missing": {"total": 0, "percentage": 0, "per_column": []},
            "duplicates": {"count": 0, "percentage": 0},
            "constant_columns": [],
            "high_cardinality_columns": [],
            "outliers": {},
            "type_inconsistencies": [],
        }
        assert run_js(f"m.buildQualityCards({json.dumps(clean)})") == []

    def test_quality_cards_empty_dataset(self):
        payload = {
            "health_score": 0,
            "issues": [
                {"type": "empty_dataset", "severity": "critical", "message": "Dataset is empty"}
            ],
        }
        cards = run_js(f"m.buildQualityCards({json.dumps(payload)})")
        assert len(cards) == 1
        assert cards[0]["id"] == "empty"
        assert cards[0]["severity"] == "critical"
        assert cards[0]["action"] is None

    def test_quality_cards_type_problem_has_no_dead_action(self):
        payload = {
            "health_score": 90,
            "issues": [
                {"type": "type_inconsistency", "severity": "warning", "message": "Columns with numeric-like strings: ['zip']"}
            ],
            "missing": {"total": 0, "percentage": 0, "per_column": []},
            "duplicates": {"count": 0, "percentage": 0},
            "constant_columns": [],
            "high_cardinality_columns": [],
            "outliers": {},
            "type_inconsistencies": ["zip"],
        }
        cards = run_js(f"m.buildQualityCards({json.dumps(payload)})")
        assert [c["id"] for c in cards] == ["type"]
        assert cards[0]["action"] is None
        assert "zip" in cards[0]["what"]

    def test_quality_cards_garbage_input(self):
        assert run_js("m.buildQualityCards(null)") == []
        assert run_js("m.buildQualityCards({})") == []

    def test_build_data_overview(self):
        stats = {
            "rows": 110,
            "columns": 5,
            "numeric_columns": 2,
            "categorical_columns": 3,
            "missing_values": 11,
            "missing_percentage": 2.0,
            "duplicate_rows": 10,
            "duplicate_percentage": 9.09,
            "memory_usage_mb": 0.05,
        }
        o = run_js(f"m.buildDataOverview({json.dumps(stats)}, {{\"health_score\": 64}})")
        assert o["rows"] == 110
        assert o["numeric"] == 2 and o["categorical"] == 3
        assert o["missingTotal"] == 11 and o["missingPct"] == 2.0
        assert o["duplicates"] == 10 and o["dupPct"] == 9.09
        assert o["healthScore"] == 64

        # No quality payload → no fabricated score.
        assert run_js(f"m.buildDataOverview({json.dumps(stats)}, null)")["healthScore"] is None
        # No stats at all → null (renderer shows a friendly error).
        assert run_js("m.buildDataOverview(null, null)") is None

    def test_data_page_error_is_always_friendly(self):
        # §Section 11: raw internals never reach the UI — fixed text + console log.
        assert (
            run_js("m.dataPageError('load data quality information', new Error('Traceback (most recent call last) File \"x.py\" line 9'))")
            == "Unable to load data quality information. Please try again."
        )
        assert (
            run_js("m.dataPageError('load EDA results', new Error('HTTP 500'))")
            == "Unable to load EDA results. Please try again."
        )
        assert (
            run_js("m.dataPageError('upload your file', new Error(''))")
            == "Unable to upload your file. Please try again."
        )

    def test_data_num_formatting(self):
        assert run_js("m.dataNum(null)") == "—"
        assert run_js("m.dataNum(undefined)") == "—"
        assert run_js("m.dataNum('oops')") == "—"
        assert run_js("m.dataNum(0.123456)") == "0.123"
        assert run_js("m.dataNum(1500)") == "1,500"
        assert run_js("m.dataNum(0)") == "0"

    def test_format_list_truncates(self):
        assert run_js("m.formatList(['a', 'b'])") == "a, b"
        assert run_js("m.formatList(['a', 'b', 'c', 'd', 'e'])") == "a, b, c, d and 1 more"


# ------------------------------------------------------------------
# Frontend source — rendering, states, actions, escaping
# ------------------------------------------------------------------

class TestFrontendSource:
    @pytest.fixture(autouse=True)
    def _load(self):
        self.src = DATA_PAGE.read_text(encoding="utf-8")
        self.api_src = API_JS.read_text(encoding="utf-8")
        self.utils_src = UTILS_JS.read_text(encoding="utf-8")
        self.index = INDEX_HTML.read_text(encoding="utf-8")

    def test_actions_navigation_present(self):
        # §Section 7 — the three required next actions, no dead buttons.
        assert "navigateTo('pipeline')" in self.src
        assert "navigateTo('arena')" in self.src
        assert "navigateTo('copilot')" in self.src
        assert "Clean Data" in self.src
        assert "Compare Models" in self.src
        assert "Ask Copilot" in self.src

    def test_empty_state_present(self):
        # §Section 10
        assert "No dataset loaded" in self.src
        assert "Upload a CSV or Excel dataset" in self.src

    def test_loading_states_present(self):
        # §Section 9 — explicit loading copy, no fake progress.
        for text in (
            "Analyzing data quality…",
            "Validating dataset…",
            "Loading profile…",
            "Loading EDA…",
            "Loading data preview…",
            "Finding a suggested target…",
            "Loading quality score…",
        ):
            assert text in self.src, f"missing loading state: {text}"
        assert "setInterval" not in self.src
        assert "Math.random" not in self.src

    def test_no_silent_catches(self):
        # §Sections 11/19 — no empty catch blocks anywhere in the new page code.
        assert not re.search(r"catch\s*\([^)]*\)\s*\{\s*\}", self.src)

    def test_errors_friendly_and_logged(self):
        assert "dataPageError(" in self.src
        assert "console.error" in self.src
        # raw exception text never interpolated into the UI
        assert "${e.message}" not in self.src
        assert "Failed to generate EDA" not in self.src  # old raw error text
        assert "Traceback" not in self.src

    def test_user_data_is_escaped(self):
        # §Section 13 — column names / cell values / sample metadata are escaped.
        assert self.src.count("arenaEscape(") >= 10
        assert "arenaEscape(display)" in self.src          # preview cell values
        assert "arenaEscape(col.name)" in self.src         # profiling column names
        assert "arenaEscape(file.name)" in self.src        # uploaded file name
        # sample click passes the name via a data attribute, not string-built JS
        assert "loadSample(this.dataset.sample)" in self.src

    def test_target_suggestion_never_auto_selected(self):
        # §Section 6
        assert "Suggested target:" in self.src
        assert "Nothing is selected automatically" in self.src
        assert "machine-learning model could learn to predict" in self.src

    def test_quality_score_comes_from_backend(self):
        # §Section 5 — the ring renders the backend health_score only (helper reads it once).
        assert "qualityRingSVG(o.healthScore)" in self.src
        assert "quality.health_score" in self.src

    def test_eda_explanations_present(self):
        # §Section 4 — beginner blurbs; no causation claim.
        assert "Correlation does not imply causation" in self.src
        assert "how values are spread across a column" in self.src

    def test_api_client_wraps_existing_endpoints(self):
        assert "getDatasetQuality" in self.api_src
        assert "getDatasetProfile" in self.api_src
        assert "validateDataset" in self.api_src
        assert "/api/quality/dataset/" in self.api_src
        assert "/api/profiling/dataset/" in self.api_src
        assert "/api/validation/dataset/" in self.api_src

    def test_bar_chart_labels_escaped(self):
        # Shared chart util: labels come from user column names.
        assert "safeLabel" in self.utils_src
        assert "_escapeHtmlForMarkdown(String(d.label" in self.utils_src

    def test_index_cache_versions_bumped(self):
        assert "pages/data.js?v=4" in self.index
        assert "js/api.js?v=5" in self.index
        assert "js/utils.js?v=5" in self.index

    def test_phase1b_scripts_untouched(self):
        # Regression guard: Phase 1B script tags unchanged.
        assert "arena_logic.js?v=1" in self.index
        assert "pages/arena.js?v=4" in self.index

    def test_no_battle_or_static_recommendation_language(self):
        # Keep Phase 1B's language rules on the Data page too.
        for banned in ("battle", "champion", "recommended", "combat"):
            assert banned not in self.src.lower()
