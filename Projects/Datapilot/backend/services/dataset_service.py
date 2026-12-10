"""
Dataset Service — bridges API layer, DB, and in-memory DataFrames.
"""

import pandas as pd
from sqlalchemy.orm import Session

from backend.db.repositories import dataset_repo
from backend.stores import datasets, data_processor


def register_dataset(
    db: Session,
    dataset_id: str,
    name: str,
    df,
    file_path: str | None = None,
    file_name: str | None = None,
    file_size: int | None = None,
    file_type: str | None = None,
    description: str | None = None,
) -> dict:
    """Create DB record + in-memory DataFrame, return the dict the frontend expects."""
    # Auto-clean: drop 100% null and constant columns
    df, dropped_cols = data_processor.auto_clean(df)

    stats = data_processor.get_quick_stats(df)

    row_count = len(df)
    col_count = len(df.columns)

    ds = dataset_repo.create_dataset(
        db,
        id=dataset_id,
        name=name,
        file_path=file_path,
        file_name=file_name,
        file_size=file_size,
        file_type=file_type,
        row_count=row_count,
        column_count=col_count,
        description=description,
        quality_score=stats.get("quality_score"),
        meta=stats,
    )

    # Keep DataFrame in memory for runtime use
    datasets[dataset_id] = {
        "id": dataset_id,
        "name": name,
        "df": df,
        "file_path": file_path,
        "db_id": ds.id,
    }

    msg = f"Dataset uploaded successfully! {row_count} rows x {col_count} columns"
    if dropped_cols:
        msg += f" (auto-cleaned: {len(dropped_cols)} column(s) removed: {dropped_cols})"

    return {
        "id": dataset_id,
        "name": name,
        "stats": stats,
        "dropped_columns": dropped_cols,
        "message": msg,
    }


def get_df(db: Session, dataset_id: str):
    """Return the dataset's DataFrame, reloading it from disk (or
    regenerating it, for a built-in sample) if the process restarted
    and the in-memory store no longer has it. Returns None if the
    dataset doesn't exist at all.
    """
    entry = datasets.get(dataset_id)
    if entry is not None:
        return entry["df"]

    ds = dataset_repo.get_dataset(db, dataset_id)
    if not ds:
        return None

    import os
    if ds.file_path and os.path.exists(ds.file_path):
        if ds.file_path.lower().endswith((".xlsx", ".xls")):
            df = pd.read_excel(ds.file_path)
        else:
            df = pd.read_csv(ds.file_path)
    else:
        # No file on disk (e.g. a built-in sample) — regenerate by name.
        df, _ = data_processor.load_sample_dataset(ds.name)

    datasets[dataset_id] = {
        "id": dataset_id,
        "name": ds.name,
        "df": df,
        "file_path": ds.file_path,
        "db_id": ds.id,
    }
    return df


def get_dataset_db(db: Session, dataset_id: str):
    return dataset_repo.get_dataset(db, dataset_id)


def list_datasets_db(db: Session):
    return dataset_repo.list_datasets(db)


def delete_dataset_db(db: Session, dataset_id: str) -> bool:
    # Also remove from in-memory store
    datasets.pop(dataset_id, None)
    return dataset_repo.delete_dataset(db, dataset_id)
