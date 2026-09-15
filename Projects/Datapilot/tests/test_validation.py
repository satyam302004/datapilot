"""Tests for the validation engine."""

import os
import tempfile

import pandas as pd
import pytest

from backend.core.validation import validate_dataframe, validate_file


class TestValidateDataframe:
    def test_valid_dataframe(self, iris_df):
        result = validate_dataframe(iris_df)
        assert result["valid"] is True
        assert result["rows"] == 150
        assert result["columns"] == 5
        assert len(result["schema"]) == 5
        assert result["errors"] == []

    def test_empty_dataframe(self, empty_df):
        result = validate_dataframe(empty_df)
        assert result["valid"] is False
        assert any("0 rows" in e for e in result["errors"])

    def test_single_column(self, single_col_df):
        result = validate_dataframe(single_col_df)
        assert result["valid"] is True
        assert result["columns"] == 1

    def test_duplicate_column_names(self):
        # pandas DataFrame with duplicate column names
        data = [[1, 2], [3, 4]]
        cols = ["a", "a"]
        df = pd.DataFrame(data, columns=cols)
        result = validate_dataframe(df)
        assert result["valid"] is False
        assert any("Duplicate" in e for e in result["errors"])

    def test_schema_detection(self, iris_df):
        result = validate_dataframe(iris_df)
        assert len(result["schema"]) == 5
        for col_info in result["schema"]:
            assert "name" in col_info
            assert "dtype" in col_info
            assert "unique" in col_info
            assert "missing" in col_info
            assert "is_numeric" in col_info


class TestValidateFile:
    def test_valid_csv(self, iris_df):
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
            iris_df.to_csv(f.name, index=False)
            path = f.name
        try:
            result = validate_file(path, "test.csv")
            assert result["valid"] is True
            assert result["file_type"] == "csv"
            assert result["rows"] == 150
        finally:
            os.unlink(path)

    def test_unsupported_format(self):
        with tempfile.NamedTemporaryFile(suffix=".parquet", delete=False) as f:
            f.write(b"fake")
            path = f.name
        try:
            result = validate_file(path, "test.parquet")
            assert result["valid"] is False
            assert any("Unsupported" in e for e in result["errors"])
        finally:
            os.unlink(path)

    def test_empty_file(self):
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
            path = f.name
        try:
            result = validate_file(path, "empty.csv")
            assert result["valid"] is False
            assert any("empty" in e.lower() for e in result["errors"])
        finally:
            os.unlink(path)

    def test_nonexistent_file(self):
        result = validate_file("/nonexistent/file.csv")
        assert result["valid"] is False
        assert any("does not exist" in e for e in result["errors"])

    @pytest.mark.skipif(
        not pytest.importorskip("openpyxl", reason="openpyxl not installed"),
        reason="openpyxl not installed",
    )
    def test_valid_excel(self, iris_df):
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            iris_df.to_excel(f.name, index=False)
            path = f.name
        try:
            result = validate_file(path, "test.xlsx")
            assert result["valid"] is True
            assert result["file_type"] == "xlsx"
        finally:
            os.unlink(path)
