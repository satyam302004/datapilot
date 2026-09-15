"""
DataPilot AI — Validation API Routes
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.core.validation import validate_file, validate_dataframe
from backend.services import dataset_service
from backend.stores import datasets
from backend.config import settings

router = APIRouter()


@router.post("/dataset/{dataset_id}")
async def validate_dataset(dataset_id: str, db: Session = Depends(get_db)):
    """Validate an already-uploaded dataset."""
    if dataset_id not in datasets:
        ds = dataset_service.get_dataset_db(db, dataset_id)
        if not ds:
            raise HTTPException(status_code=404, detail="Dataset not found")

    df = datasets[dataset_id]["df"]
    result = validate_dataframe(df)
    result["dataset_id"] = dataset_id
    result["name"] = datasets[dataset_id].get("name", "")
    return result


@router.post("/file")
async def validate_uploaded_file(file_path: str):
    """Validate a file on disk by path. Only files within UPLOAD_DIR are allowed."""
    import os
    if not os.path.isabs(file_path):
        file_path = str(settings.UPLOAD_DIR / file_path)
    real_path = os.path.realpath(file_path)
    allowed_dir = os.path.realpath(str(settings.UPLOAD_DIR))
    if not real_path.startswith(allowed_dir):
        raise HTTPException(status_code=400, detail="Access denied: path outside uploads directory")
    result = validate_file(file_path)
    return result
