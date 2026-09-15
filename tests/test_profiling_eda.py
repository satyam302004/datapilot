"""Tests for profiling and EDA services."""

import numpy as np
import pandas as pd
import pytest

from backend.services.profiling_service import profile_dataset
from backend.services.eda_service import run_eda


class TestProfiling:
    def test_profile_returns_overview(self, iris_df):
        result = profile_dataset(iris_df)
        assert "overview" in result
        assert result["overview"]["rows"] == 150
        assert result["overview"]["columns"] == 5

    def test_profile_returns_columns(self, iris_df):
        result = profile_dataset(iris_df)
        assert "columns" in result
        assert len(result["columns"]) == 5
        for col in result["columns"]:
            assert "name" in col
            assert "dtype" in col
            assert "is_numeric" in col

    def test_profile_numeric_stats(self, iris_df):
        result = profile_dataset(iris_df)
        numeric_cols = [c for c in result["columns"] if c["is_numeric"]]
        assert len(numeric_cols) > 0
        for col in numeric_cols:
            assert "mean" in col
            assert "std" in col
            assert "min" in col
            assert "max" in col

    def test_profile_categorical_stats(self, iris_df):
        result = profile_dataset(iris_df)
        cat_cols = [c for c in result["columns"] if not c["is_numeric"]]
        assert len(cat_cols) > 0
        for col in cat_cols:
            assert "top_values" in col

    def test_profile_single_column(self, single_col_df):
        result = profile_dataset(single_col_df)
        assert result["overview"]["columns"] == 1
        assert len(result["columns"]) == 1


class TestEDA:
    def test_eda_returns_all_sections(self, iris_df):
        result = run_eda(iris_df)
        assert "overview" in result
        assert "columns" in result
        assert "distributions" in result
        assert "correlations" in result
        assert "missing_matrix" in result
        assert "outliers" in result

    def test_eda_distributions(self, iris_df):
        result = run_eda(iris_df)
        assert len(result["distributions"]) > 0
        for col_name, dist in result["distributions"].items():
            assert "histogram" in dist
            assert "counts" in dist["histogram"]
            assert "edges" in dist["histogram"]

    def test_eda_correlations(self, iris_df):
        result = run_eda(iris_df)
        assert result["correlations"] is not None
        assert "columns" in result["correlations"]
        assert "matrix" in result["correlations"]

    def test_eda_missing_matrix(self, iris_df):
        result = run_eda(iris_df)
        assert "columns" in result["missing_matrix"]
        assert "counts" in result["missing_matrix"]

    def test_eda_outliers(self, iris_df):
        result = run_eda(iris_df)
        assert isinstance(result["outliers"], dict)

    def test_eda_with_missing_data(self, messy_df):
        result = run_eda(messy_df)
        assert result["overview"]["missing_values"] > 0
