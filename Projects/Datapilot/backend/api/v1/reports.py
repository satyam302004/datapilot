"""
Reports API Routes — Generate and download JSON/PDF business reports.
"""

import logging
import os
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from backend.db.session import get_db
from backend.services import report_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/json/{dataset_id}")
async def generate_json_report(dataset_id: str, model_id: str = Query(default=None), db: Session = Depends(get_db)):
    try:
        return report_service.generate_json_report(dataset_id, model_id, db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/pdf/{dataset_id}")
async def generate_pdf_report(dataset_id: str, model_id: str = Query(default=None), db: Session = Depends(get_db)):
    try:
        filepath = report_service.generate_pdf_report(dataset_id, model_id, db)
        filename = os.path.basename(filepath)
        return FileResponse(
            path=filepath,
            filename=filename,
            media_type="application/pdf",
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception:
        logger.exception("PDF report generation failed")
        raise HTTPException(status_code=500, detail="PDF generation failed. Please try again or contact support if the issue persists.")


@router.get("/latest/{dataset_id}")
async def get_latest_report(dataset_id: str):
    filepath = report_service.get_report_path(dataset_id)
    if not filepath or not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="No report found for this dataset")
    filename = os.path.basename(filepath)
    return FileResponse(
        path=filepath,
        filename=filename,
        media_type="application/pdf",
    )
