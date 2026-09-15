"""
DataPilot AI — Data Quality Assessment Engine
Calculates data health metrics and quality scores.
"""

import numpy as np
import pandas as pd


def assess_quality(df: pd.DataFrame) -> dict:
    """Comprehensive data quality assessment. Returns structured results."""
    if df is None or len(df) == 0 or len(df.columns) == 0:
        return {
            "health_score": 0,
            "issues": [{"type": "empty_dataset", "severity": "critical", "message": "Dataset is empty"}],
            "summary": {},
        }

    issues = []
    n_rows = len(df)
    n_cols = len(df.columns)

    # --- Missing values ---
    missing_per_col = df.isnull().sum()
    total_missing = int(missing_per_col.sum())
    missing_pct = round(total_missing / (n_rows * n_cols) * 100, 2) if n_rows > 0 else 0
    cols_with_missing = [
        {"name": str(c), "missing": int(missing_per_col[c]), "missing_pct": round(missing_per_col[c] / n_rows * 100, 2)}
        for c in df.columns if missing_per_col[c] > 0
    ]

    if missing_pct > 50:
        issues.append({"type": "high_missing", "severity": "critical", "message": f"Dataset is {missing_pct}% missing"})
    elif missing_pct > 20:
        issues.append({"type": "moderate_missing", "severity": "warning", "message": f"Dataset is {missing_pct}% missing"})
    elif missing_pct > 0:
        issues.append({"type": "low_missing", "severity": "info", "message": f"Dataset is {missing_pct}% missing"})

    # --- Duplicates ---
    n_duplicates = int(df.duplicated().sum())
    dup_pct = round(n_duplicates / n_rows * 100, 2) if n_rows > 0 else 0

    if dup_pct > 10:
        issues.append({"type": "high_duplicates", "severity": "warning", "message": f"{n_duplicates} duplicate rows ({dup_pct}%)"})
    elif dup_pct > 0:
        issues.append({"type": "low_duplicates", "severity": "info", "message": f"{n_duplicates} duplicate rows ({dup_pct}%)"})

    # --- Constant columns ---
    constant_cols = [str(c) for c in df.columns if df[c].nunique() <= 1]
    if constant_cols:
        issues.append({"type": "constant_columns", "severity": "warning", "message": f"Constant columns: {constant_cols}"})

    # --- High cardinality ---
    high_card_cols = []
    for col in df.columns:
        if not pd.api.types.is_numeric_dtype(df[col]):
            unique_ratio = df[col].nunique() / n_rows if n_rows > 0 else 0
            if unique_ratio > 0.9 and df[col].nunique() > 50:
                high_card_cols.append(str(col))
    if high_card_cols:
        issues.append({"type": "high_cardinality", "severity": "info", "message": f"High cardinality columns: {high_card_cols}"})

    # --- Outliers (numeric columns) ---
    outlier_summary = {}
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    total_outliers = 0
    for col in numeric_cols:
        clean = df[col].dropna()
        if len(clean) < 4:
            continue
        Q1 = float(clean.quantile(0.25))
        Q3 = float(clean.quantile(0.75))
        IQR = Q3 - Q1
        lower = Q1 - 1.5 * IQR
        upper = Q3 + 1.5 * IQR
        count = int(((clean < lower) | (clean > upper)).sum())
        total_outliers += count
        if count > 0:
            outlier_summary[str(col)] = {
                "count": count,
                "percentage": round(count / n_rows * 100, 2),
            }

    if total_outliers > 0:
        issues.append({"type": "outliers", "severity": "info", "message": f"{total_outliers} total outliers across numeric columns"})

    # --- Data type inconsistencies ---
    type_inconsistencies = []
    for col in df.columns:
        if not pd.api.types.is_numeric_dtype(df[col]):
            non_null = df[col].dropna()
            if len(non_null) > 0:
                numeric_like = non_null.astype(str).str.match(r'^-?\d+\.?\d*$').sum()
                if numeric_like / len(non_null) > 0.8 and len(non_null) > 10:
                    type_inconsistencies.append(str(col))
    if type_inconsistencies:
        issues.append({
            "type": "type_inconsistency",
            "severity": "warning",
            "message": f"Columns with numeric-like strings: {type_inconsistencies}",
        })

    # --- Health score (0-100) ---
    score = 100.0
    if missing_pct > 0:
        score -= min(missing_pct * 2, 30)
    if dup_pct > 5:
        score -= min(dup_pct, 20)
    if constant_cols:
        score -= len(constant_cols) * 5
    if total_outliers > n_rows * 0.05:
        score -= 10
    if type_inconsistencies:
        score -= len(type_inconsistencies) * 3
    score = max(0, round(score))

    return {
        "health_score": score,
        "rows": n_rows,
        "columns": n_cols,
        "missing": {
            "total": total_missing,
            "percentage": missing_pct,
            "per_column": cols_with_missing,
        },
        "duplicates": {
            "count": n_duplicates,
            "percentage": dup_pct,
        },
        "constant_columns": constant_cols,
        "high_cardinality_columns": high_card_cols,
        "outliers": outlier_summary,
        "type_inconsistencies": type_inconsistencies,
        "issues": issues,
    }
