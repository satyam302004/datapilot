"""
DataPilot AI — Dataset API Routes
"""

import os
import uuid
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException, Query, Depends
from sqlalchemy.orm import Session
import pandas as pd

from backend.config import settings
from backend.db.session import get_db
from backend.services import dataset_service
from backend.stores import datasets, data_processor

router = APIRouter()


@router.post("/upload")
async def upload_dataset(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload and parse a CSV/Excel dataset"""
    try:
        content = await file.read()

        # Save file to disk
        dataset_id = uuid.uuid4().hex[:12]
        file_path = settings.UPLOAD_DIR / f"{dataset_id}_{file.filename}"
        with open(file_path, "wb") as f:
            f.write(content)

        # Parse dataset
        if file.filename.endswith(".csv"):
            df = pd.read_csv(file_path)
        elif file.filename.endswith((".xlsx", ".xls")):
            df = pd.read_excel(file_path)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Use CSV or Excel.")

        return dataset_service.register_dataset(
            db=db,
            dataset_id=dataset_id,
            name=file.filename,
            df=df,
            file_path=str(file_path),
            file_name=file.filename,
            file_size=len(content),
            file_type=file.filename.rsplit(".", 1)[-1] if "." in file.filename else None,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/samples")
async def list_sample_datasets():
    """List available sample datasets"""
    samples = data_processor.get_sample_datasets()
    return {"datasets": samples}


@router.post("/samples/{name}")
async def load_sample_dataset(name: str, db: Session = Depends(get_db)):
    """Load a built-in sample dataset (idempotent — returns existing if already loaded)"""
    try:
        # Generate a stable ID from the sample name
        import hashlib
        dataset_id = hashlib.md5(name.encode()).hexdigest()[:8]

        # Return from memory if already loaded
        if dataset_id in datasets:
            return {
                "id": dataset_id,
                "name": name,
                "stats": data_processor.get_quick_stats(datasets[dataset_id]["df"]),
                "message": "Dataset already loaded",
            }

        # Also check DB — if exists, just load into memory
        existing = dataset_service.get_dataset_db(db, dataset_id)
        if existing:
            # Reload into memory from the sample source
            df, description = data_processor.load_sample_dataset(name)
            datasets[dataset_id] = {
                "id": dataset_id,
                "name": name,
                "df": df,
                "file_path": None,
                "db_id": existing.id,
            }
            return {
                "id": dataset_id,
                "name": name,
                "stats": data_processor.get_quick_stats(df),
                "message": "Dataset loaded from database",
            }

        df, description = data_processor.load_sample_dataset(name)

        return dataset_service.register_dataset(
            db=db,
            dataset_id=dataset_id,
            name=name,
            df=df,
            description=description,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{dataset_id}/eda")
async def get_eda(dataset_id: str, db: Session = Depends(get_db)):
    """Get full auto-EDA for a dataset"""
    if dataset_id not in datasets:
        ds = dataset_service.get_dataset_db(db, dataset_id)
        if not ds:
            raise HTTPException(status_code=404, detail="Dataset not found")

    df = datasets[dataset_id]["df"]
    eda = data_processor.full_eda(df)
    return eda


@router.get("/{dataset_id}/columns")
async def get_columns(dataset_id: str, db: Session = Depends(get_db)):
    """Get column information for a dataset"""
    if dataset_id not in datasets:
        ds = dataset_service.get_dataset_db(db, dataset_id)
        if not ds:
            raise HTTPException(status_code=404, detail="Dataset not found")

    df = datasets[dataset_id]["df"]
    columns = data_processor.get_column_info(df)
    return {"columns": columns}


@router.get("/{dataset_id}/preview")
async def preview_data(dataset_id: str, rows: int = Query(default=20, le=100), db: Session = Depends(get_db)):
    """Get a preview of the dataset rows"""
    if dataset_id not in datasets:
        ds = dataset_service.get_dataset_db(db, dataset_id)
        if not ds:
            raise HTTPException(status_code=404, detail="Dataset not found")

    df = datasets[dataset_id]["df"]
    preview = df.head(rows).fillna("null")
    return {
        "columns": list(df.columns),
        "data": preview.values.tolist(),
        "total_rows": len(df),
    }
