"""
DataPilot AI — Data Cleaning Service
Orchestrates cleaning operations with versioning.
Never destroys the original dataset.
"""

import uuid
from datetime import datetime, timezone

import pandas as pd

from backend.stores import datasets, data_processor
from backend.db.repositories import dataset_repo


def _get_next_version_number(db, dataset_id: str) -> int:
    from backend.db.models import DatasetVersion
    latest = (
        db.query(DatasetVersion)
        .filter(DatasetVersion.dataset_id == dataset_id)
        .order_by(DatasetVersion.version_number.desc())
        .first()
    )
    return (latest.version_number + 1) if latest else 1


def clean_dataset(db, dataset_id: str, operations: list[dict]) -> dict:
    """
    Apply cleaning operations to a dataset. Returns a new cleaned dataset.
    Original dataset is preserved.
    """
    if dataset_id not in datasets:
        raise ValueError(f"Dataset {dataset_id} not found")

    original_df = datasets[dataset_id]["df"].copy()
    original_name = datasets[dataset_id].get("name", "dataset")
    before_rows = len(original_df)
    before_cols = len(original_df.columns)

    df = original_df.copy()
    ops_performed = []

    for op in operations:
        action = op.get("action", "")
        columns = op.get("columns", [])

        before_count = len(df)
        before_nulls = int(df.isnull().sum().sum())

        if action == "fill_missing_mean":
            target_cols = columns if columns else df.select_dtypes(include=["number"]).columns.tolist()
            for col in target_cols:
                if col in df.columns and pd.api.types.is_numeric_dtype(df[col]):
                    df[col] = df[col].fillna(df[col].mean())
        elif action == "fill_missing_median":
            target_cols = columns if columns else df.select_dtypes(include=["number"]).columns.tolist()
            for col in target_cols:
                if col in df.columns and pd.api.types.is_numeric_dtype(df[col]):
                    df[col] = df[col].fillna(df[col].median())
        elif action == "fill_missing_mode":
            target_cols = columns if columns else df.columns.tolist()
            for col in target_cols:
                if col in df.columns:
                    mode_val = df[col].mode()
                    df[col] = df[col].fillna(mode_val.iloc[0] if len(mode_val) > 0 else "Unknown")
        elif action == "drop_missing":
            target_cols = columns if columns else df.columns.tolist()
            df = df.dropna(subset=target_cols)
        elif action == "drop_duplicates":
            df = df.drop_duplicates()
        elif action == "drop_columns":
            target_cols = columns if columns else []
            df = df.drop(columns=[c for c in target_cols if c in df.columns], errors="ignore")
        elif action == "remove_outliers":
            target_cols = columns if columns else df.select_dtypes(include=["number"]).columns.tolist()
            for col in target_cols:
                if col in df.columns and pd.api.types.is_numeric_dtype(df[col]):
                    Q1 = df[col].quantile(0.25)
                    Q3 = df[col].quantile(0.75)
                    IQR = Q3 - Q1
                    df = df[(df[col] >= Q1 - 1.5 * IQR) & (df[col] <= Q3 + 1.5 * IQR)]
        elif action == "encode_label":
            from sklearn.preprocessing import LabelEncoder
            target_cols = columns if columns else df.select_dtypes(include=["object"]).columns.tolist()
            for col in target_cols:
                if col in df.columns and not pd.api.types.is_numeric_dtype(df[col]):
                    le = LabelEncoder()
                    df[col] = le.fit_transform(df[col].astype(str))
        elif action == "scale_standard":
            from sklearn.preprocessing import StandardScaler
            target_cols = columns if columns else df.select_dtypes(include=["number"]).columns.tolist()
            scaler = StandardScaler()
            for col in target_cols:
                if col in df.columns and pd.api.types.is_numeric_dtype(df[col]):
                    df[col] = scaler.fit_transform(df[[col]])
        elif action == "scale_minmax":
            from sklearn.preprocessing import MinMaxScaler
            target_cols = columns if columns else df.select_dtypes(include=["number"]).columns.tolist()
            scaler = MinMaxScaler()
            for col in target_cols:
                if col in df.columns and pd.api.types.is_numeric_dtype(df[col]):
                    df[col] = scaler.fit_transform(df[[col]])
        else:
            ops_performed.append({"action": action, "status": "skipped", "reason": "unknown action"})
            continue

        after_count = len(df)
        after_nulls = int(df.isnull().sum().sum())
        ops_performed.append({
            "action": action,
            "columns": columns,
            "status": "applied",
            "rows_before": before_count,
            "rows_after": after_count,
            "nulls_before": before_nulls,
            "nulls_after": after_nulls,
        })

    # Create new dataset entry (original preserved)
    new_id = str(uuid.uuid4())[:8]
    cleaned_name = f"{original_name} (cleaned)"
    stats = data_processor.get_quick_stats(df)

    dataset_repo.create_dataset(
        db,
        id=new_id,
        name=cleaned_name,
        row_count=len(df),
        column_count=len(df.columns),
        description=f"Cleaned version of {original_name}",
        quality_score=stats.get("quality_score"),
        meta=stats,
    )

    # Store in memory
    datasets[new_id] = {
        "id": new_id,
        "name": cleaned_name,
        "df": df,
    }

    # Record version
    from backend.db.models import DatasetVersion
    version = DatasetVersion(
        dataset_id=dataset_id,
        version_number=_get_next_version_number(db, dataset_id),
        file_path=None,
        row_count=len(df),
        column_count=len(df.columns),
        change_description=f"Cleaning: {', '.join(op.get('action', '') for op in operations)}",
        pipeline_snapshot={"operations": ops_performed},
    )
    db.add(version)
    db.commit()

    return {
        "cleaned_dataset_id": new_id,
        "name": cleaned_name,
        "original_dataset_id": dataset_id,
        "before": {"rows": before_rows, "columns": before_cols},
        "after": {"rows": len(df), "columns": len(df.columns)},
        "operations": ops_performed,
        "stats": stats,
        "message": f"Cleaning complete. {before_rows} -> {len(df)} rows.",
    }
