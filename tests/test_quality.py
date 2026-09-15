"""Tests for the quality assessment engine."""

import numpy as np
import pandas as pd
import pytest

from backend.core.quality import assess_quality


class TestAssessQuality:
    def test_healthy_dataset(self, iris_df):
        result = assess_quality(iris_df)
        assert result["health_score"] > 80
        assert result["rows"] == 150
        assert result["columns"] == 5

    def test_missing_values(self, messy_df):
        result = assess_quality(messy_df)
        assert result["missing"]["total"] > 0
        assert result["missing"]["percentage"] > 0
        assert len(result["missing"]["per_column"]) > 0

    def test_duplicates(self, messy_df):
        result = assess_quality(messy_df)
        assert result["duplicates"]["count"] > 0
        assert result["duplicates"]["percentage"] > 0

    def test_constant_columns(self, messy_df):
        result = assess_quality(messy_df)
        assert "constant" in result["constant_columns"]

    def test_high_cardinality(self, messy_df):
        result = assess_quality(messy_df)
        assert "high_card" in result["high_cardinality_columns"]

    def test_outliers_detected(self):
        np.random.seed(42)
        data = np.concatenate([np.random.normal(0, 1, 95), np.array([100, 101, 102, 103, 104])])
        df = pd.DataFrame({"x": data})
        result = assess_quality(df)
        assert "x" in result["outliers"]

    def test_empty_dataset(self, empty_df):
        result = assess_quality(empty_df)
        assert result["health_score"] == 0

    def test_health_score_decreases_with_issues(self, messy_df):
        result = assess_quality(messy_df)
        assert result["health_score"] < 100
        assert len(result["issues"]) > 0

    def test_issues_have_severity(self, messy_df):
        result = assess_quality(messy_df)
        for issue in result["issues"]:
            assert "type" in issue
            assert "severity" in issue
            assert "message" in issue
            assert issue["severity"] in ("critical", "warning", "info")

    def test_type_inconsistency_detection(self):
        # Need >80% numeric-like AND >10 non-null values
        vals = [str(i) for i in range(20)] + ["abc"]
        df = pd.DataFrame({"mixed": vals})
        result = assess_quality(df)
        assert "mixed" in result["type_inconsistencies"]
