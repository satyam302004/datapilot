"""
DataPilot AI — Pre-flight Dataset Checks

Warns users about dataset issues before training begins.
Does NOT block training — returns warnings and suggestions.
"""

import numpy as np
import pandas as pd


def preflight_checks(df: pd.DataFrame, target_column: str, feature_columns: list = None) -> dict:
    """
    Run diagnostic checks on the dataset before training.
    Returns warnings, suggestions, and auto-excludeable features.
    """
    warnings = []
    suggestions = []
    info = {}

    n_rows = len(df)
    if n_rows == 0:
        return {"warnings": ["Dataset is empty"], "suggestions": [], "info": {}, "auto_exclude": []}

    # --- Target cardinality check ---
    if target_column and target_column in df.columns:
        target = df[target_column]
        n_unique = target.nunique()
        cardinality_pct = round(n_unique / n_rows * 100, 1)
        info["target_unique"] = n_unique
        info["target_cardinality_pct"] = cardinality_pct

        if cardinality_pct > 80:
            warnings.append(
                f"⚠️ Very high-cardinality target: '{target_column}' has {n_unique} unique values "
                f"across {n_rows} rows ({cardinality_pct}%). Most classes have only 1 example — "
                f"classification will be unreliable."
            )
            suggestions.append(
                "Consider using a target with fewer categories (e.g., 'season' instead of 'date'), "
                "or binning/encoding the target to reduce cardinality."
            )
        elif cardinality_pct > 50:
            warnings.append(
                f"⚠️ High-cardinality target: '{target_column}' has {n_unique} unique values "
                f"({cardinality_pct}% of rows). Results may be noisy."
            )
            suggestions.append("Group rare categories or use a different target column.")
        elif n_unique == 1:
            warnings.append(f"🚫 Target '{target_column}' has only 1 unique value — cannot train.")

        # Check class distribution
        if 1 < n_unique < n_rows:
            class_counts = target.value_counts()
            min_count = class_counts.min()
            if min_count == 1:
                n_single = int((class_counts == 1).sum())
                warnings.append(
                    f"⚠️ {n_single} class(es) have only 1 example — "
                    f"these cannot appear in both train and test sets."
                )

    # --- Feature checks ---
    features_to_check = feature_columns or [c for c in df.columns if c != target_column]

    null_features = []
    constant_features = []
    high_null_features = []

    for col in features_to_check:
        if col not in df.columns:
            continue
        series = df[col]

        # 100% null
        if series.isnull().all():
            null_features.append(col)
            continue

        # Constant (only 1 unique value)
        if series.nunique() <= 1:
            constant_features.append(col)
            continue

        # High null percentage
        null_pct = series.isnull().mean() * 100
        if null_pct > 80:
            high_null_features.append({"column": col, "missing_pct": round(null_pct, 1)})

    if null_features:
        warnings.append(
            f"🚫 {len(null_features)} feature(s) are 100% null: {null_features}"
        )
        suggestions.append("These columns will be automatically excluded from training.")

    if constant_features:
        warnings.append(
            f"🚫 {len(constant_features)} feature(s) are constant (no variation): {constant_features}"
        )
        suggestions.append("These columns carry no predictive information and will be excluded.")

    if high_null_features:
        cols_info = ", ".join(f"{c['column']} ({c['missing_pct']}%)" for c in high_null_features)
        warnings.append(f"⚠️ {len(high_null_features)} feature(s) have >80% null values: {cols_info}")
        suggestions.append("Consider imputation or dropping these columns.")

    # --- Data leakage check ---
    if target_column and target_column in df.columns:
        target_series = df[target_column]
        for col in features_to_check:
            if col in df.columns and col != target_column:
                try:
                    if df[col].equals(target_series):
                        warnings.append(
                            f"🚨 Potential data leakage: feature '{col}' is identical to target '{target_column}'."
                        )
                        suggestions.append(f"Remove '{col}' from features — it directly leaks the answer.")
                except Exception:
                    pass

    # --- Sample size check ---
    if n_rows < 50:
        warnings.append(f"⚠️ Very small dataset ({n_rows} rows). Results may not be statistically meaningful.")
    elif n_rows < 200:
        warnings.append(f"ℹ️ Small dataset ({n_rows} rows). Consider collecting more data for reliable results.")

    # --- Auto-exclude list ---
    auto_exclude = null_features + constant_features
    if auto_exclude:
        suggestions.append(f"Auto-excluded features: {auto_exclude}.")

    info["null_features"] = null_features
    info["constant_features"] = constant_features
    info["high_null_features"] = high_null_features
    info["n_rows"] = n_rows
    info["n_features"] = len(features_to_check)

    return {
        "warnings": warnings,
        "suggestions": suggestions,
        "info": info,
        "auto_exclude": auto_exclude,
    }
