"""Tests for the cleaning service."""

import numpy as np
import pandas as pd
import pytest

from backend.core.quality import assess_quality


class TestCleaningOperations:
    """Test cleaning logic directly on DataFrames (no DB dependency)."""

    def test_fill_missing_mean(self):
        df = pd.DataFrame({"x": [1.0, np.nan, 3.0, 4.0, np.nan]})
        mean_val = df["x"].mean()
        df["x"] = df["x"].fillna(df["x"].mean())
        assert df["x"].isnull().sum() == 0
        assert abs(df["x"].iloc[1] - mean_val) < 0.01

    def test_fill_missing_median(self):
        df = pd.DataFrame({"x": [1.0, 100.0, np.nan, 3.0, 4.0]})
        median_val = df["x"].median()
        df["x"] = df["x"].fillna(df["x"].median())
        assert df["x"].isnull().sum() == 0

    def test_fill_missing_mode(self):
        df = pd.DataFrame({"cat": ["a", "b", "a", "a", None]})
        mode_val = df["cat"].mode().iloc[0]
        df["cat"] = df["cat"].fillna(mode_val)
        assert df["cat"].isnull().sum() == 0
        assert mode_val == "a"

    def test_drop_duplicates(self):
        df = pd.DataFrame({"x": [1, 2, 3, 1, 2], "y": [4, 5, 6, 4, 5]})
        before = len(df)
        df = df.drop_duplicates()
        assert len(df) == 3
        assert len(df) < before

    def test_drop_missing(self):
        df = pd.DataFrame({"x": [1, np.nan, 3], "y": [4, 5, 6]})
        df = df.dropna()
        assert len(df) == 2

    def test_drop_columns(self):
        df = pd.DataFrame({"a": [1, 2], "b": [3, 4], "c": [5, 6]})
        df = df.drop(columns=["b"])
        assert list(df.columns) == ["a", "c"]

    def test_remove_outliers(self):
        df = pd.DataFrame({"x": list(range(95)) + [1000, 1001, 1002, 1003, 1004]})
        Q1 = df["x"].quantile(0.25)
        Q3 = df["x"].quantile(0.75)
        IQR = Q3 - Q1
        before = len(df)
        df = df[(df["x"] >= Q1 - 1.5 * IQR) & (df["x"] <= Q3 + 1.5 * IQR)]
        assert len(df) < before

    def test_encode_label(self):
        from sklearn.preprocessing import LabelEncoder
        df = pd.DataFrame({"color": ["red", "blue", "green", "red"]})
        le = LabelEncoder()
        df["color"] = le.fit_transform(df["color"])
        assert pd.api.types.is_numeric_dtype(df["color"])

    def test_cleaned_quality_improves(self, messy_df):
        """Cleaning should improve quality score."""
        before = assess_quality(messy_df)["health_score"]
        df = messy_df.dropna(subset=["age"]).drop_duplicates()
        after = assess_quality(df)["health_score"]
        assert after >= before

    def test_original_not_modified(self, messy_df):
        """Cleaning operations should not modify the original."""
        original_len = len(messy_df)
        _ = messy_df.dropna()
        assert len(messy_df) == original_len
