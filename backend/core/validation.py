"""
DataPilot AI — Dataset Validation Engine
Validates uploaded datasets before downstream processing.
"""

import os
from pathlib import Path

import pandas as pd


SUPPORTED_FORMATS = {".csv", ".xlsx", ".xls"}
MAX_FILE_SIZE_MB = 500


def validate_file(file_path: str, file_name: str = "") -> dict:
    """Validate a file on disk. Returns structured validation result."""
    errors = []
    warnings = []
    schema = []

    path = Path(file_path)

    # File existence
    if not path.exists():
        return {"valid": False, "errors": ["File does not exist"], "warnings": [], "schema": []}

    # File size
    file_size_mb = path.stat().st_size / (1024 * 1024)
    if file_size_mb > MAX_FILE_SIZE_MB:
        warnings.append(f"File is large: {file_size_mb:.1f} MB (limit: {MAX_FILE_SIZE_MB} MB)")

    # Format check
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_FORMATS:
        return {
            "valid": False,
            "errors": [f"Unsupported format '{suffix}'. Use: {', '.join(sorted(SUPPORTED_FORMATS))}"],
            "warnings": [],
            "schema": [],
        }

    # Empty file check
    if path.stat().st_size == 0:
        return {"valid": False, "errors": ["File is empty (0 bytes)"], "warnings": [], "schema": []}

    # Try to read
    try:
        if suffix == ".csv":
            df = pd.read_csv(file_path, nrows=100)
            full_df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path, nrows=100)
            full_df = pd.read_excel(file_path)
    except Exception as e:
        return {"valid": False, "errors": [f"Cannot read file: {e}"], "warnings": [], "schema": []}

    # Empty dataset
    if len(full_df) == 0:
        return {"valid": False, "errors": ["Dataset has 0 rows"], "warnings": [], "schema": []}

    if len(full_df.columns) == 0:
        return {"valid": False, "errors": ["Dataset has 0 columns"], "warnings": [], "schema": []}

    # Duplicate column names
    dup_cols = [c for c in full_df.columns if list(full_df.columns).count(c) > 1]
    if dup_cols:
        errors.append(f"Duplicate column names: {list(set(dup_cols))}")

    # Invalid column names (non-printable, whitespace-only)
    for col in full_df.columns:
        name = str(col).strip()
        if not name:
            errors.append(f"Column with empty/whitespace-only name found")
        elif name != name.strip():
            warnings.append(f"Column '{name}' has leading/trailing whitespace")

    # Schema detection
    for col in full_df.columns:
        dtype_str = str(full_df[col].dtype)
        unique_count = int(full_df[col].nunique())
        missing_count = int(full_df[col].isnull().sum())
        schema.append({
            "name": str(col),
            "dtype": dtype_str,
            "unique": unique_count,
            "missing": missing_count,
            "is_numeric": pd.api.types.is_numeric_dtype(full_df[col]),
        })

    return {
        "valid": len(errors) == 0,
        "file_type": suffix.lstrip("."),
        "file_size_mb": round(file_size_mb, 2),
        "rows": len(full_df),
        "columns": len(full_df.columns),
        "schema": schema,
        "warnings": warnings,
        "errors": errors,
    }


def validate_dataframe(df: pd.DataFrame) -> dict:
    """Validate an already-loaded DataFrame."""
    errors = []
    warnings = []

    if df is None or not isinstance(df, pd.DataFrame):
        return {"valid": False, "errors": ["Input is not a DataFrame"], "warnings": [], "schema": []}

    if len(df) == 0:
        return {"valid": False, "errors": ["DataFrame has 0 rows"], "warnings": [], "schema": []}

    if len(df.columns) == 0:
        return {"valid": False, "errors": ["DataFrame has 0 columns"], "warnings": [], "schema": []}

    # Duplicate columns
    dup_cols = [c for c in df.columns if list(df.columns).count(c) > 1]
    if dup_cols:
        errors.append(f"Duplicate column names: {list(set(dup_cols))}")

    # Schema
    schema = []
    for i, col in enumerate(df.columns):
        series = df.iloc[:, i] if dup_cols else df[col]
        dtype_str = str(series.dtype)
        unique_count = int(series.nunique())
        missing_count = int(series.isnull().sum())
        schema.append({
            "name": str(col),
            "dtype": dtype_str,
            "unique": unique_count,
            "missing": missing_count,
            "is_numeric": pd.api.types.is_numeric_dtype(series),
        })

    return {
        "valid": len(errors) == 0,
        "file_type": None,
        "file_size_mb": None,
        "rows": len(df),
        "columns": len(df.columns),
        "schema": schema,
        "warnings": warnings,
        "errors": errors,
    }
