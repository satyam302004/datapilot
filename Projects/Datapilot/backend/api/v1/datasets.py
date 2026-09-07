"""
DataPilot AI — Dataset API Routes
Handles dataset upload, sample datasets, EDA, columns, and preview.
"""

import uuid
from datetime import datetime

from fastapi import APIRouter, UploadFile, File, HTTPException, Query
import pandas as pd

from backend.stores import datasets, data_processor
from backend.config import settings

router = APIRouter()


@router.post("/upload")
async def upload_dataset(file: UploadFile = File(...)):
    """Upload and parse a CSV/Excel dataset"""
    try:
        dataset_id = str(uuid.uuid4())[:8]
        content = await file.read()

        # Save file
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

        # Store dataset
        datasets[dataset_id] = {
            "id": dataset_id,
            "name": file.filename,
            "df": df,
            "uploaded_at": datetime.now().isoformat(),
            "file_path": str(file_path)
        }

        # Generate quick stats
        stats = data_processor.get_quick_stats(df)

        return {
            "id": dataset_id,
            "name": file.filename,
            "stats": stats,
            "message": f"Dataset uploaded successfully! {len(df)} rows x {len(df.columns)} columns"
        }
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
async def load_sample_dataset(name: str):
    """Load a built-in sample dataset"""
    try:
        df, description = data_processor.load_sample_dataset(name)
        dataset_id = str(uuid.uuid4())[:8]

        datasets[dataset_id] = {
            "id": dataset_id,
            "name": name,
            "df": df,
            "uploaded_at": datetime.now().isoformat(),
            "description": description
        }

        stats = data_processor.get_quick_stats(df)

        return {
            "id": dataset_id,
            "name": name,
            "description": description,
            "stats": stats,
            "message": f"Sample dataset '{name}' loaded! {len(df)} rows x {len(df.columns)} columns"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{dataset_id}/eda")
async def get_eda(dataset_id: str):
    """Get full auto-EDA for a dataset"""
    if dataset_id not in datasets:
        raise HTTPException(status_code=404, detail="Dataset not found")

    df = datasets[dataset_id]["df"]
    eda = data_processor.full_eda(df)
    return eda


@router.get("/{dataset_id}/columns")
async def get_columns(dataset_id: str):
    """Get column information for a dataset"""
    if dataset_id not in datasets:
        raise HTTPException(status_code=404, detail="Dataset not found")

    df = datasets[dataset_id]["df"]
    columns = data_processor.get_column_info(df)
    return {"columns": columns}


@router.get("/{dataset_id}/preview")
async def preview_data(dataset_id: str, rows: int = Query(default=20, le=100)):
    """Get a preview of the dataset rows"""
    if dataset_id not in datasets:
        raise HTTPException(status_code=404, detail="Dataset not found")

    df = datasets[dataset_id]["df"]
    preview = df.head(rows).fillna("null")
    return {
        "columns": list(df.columns),
        "data": preview.values.tolist(),
        "total_rows": len(df)
    }
