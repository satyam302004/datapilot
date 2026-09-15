"""
DataPilot AI — AI Copilot API Routes

Integrated copilot combining RAG, DataPilot context, and Ollama generation.
"""

import os
import numpy as np
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from backend.db.session import get_db
from backend.services import rag_service, experiment_service
from backend.stores import datasets, data_processor
from backend.core.ai_copilot import AICopilot
from backend.config import settings

router = APIRouter()


@router.post("/chat")
async def copilot_chat(request: dict, db: Session = Depends(get_db)):
    """AI Copilot chat — RAG + DataPilot context + Ollama"""
    message = request.get("message", "")
    context = request.get("context", {})
    messages = request.get("messages", [])

    dataset_id = context.get("dataset_id")
    model_id = context.get("model_id")

    formatted_messages = []
    for m in messages:
        if isinstance(m, dict):
            formatted_messages.append({"role": m.get("role", "user"), "content": m.get("content", "")})

    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/api/generate")
    ollama_model = os.getenv("OLLAMA_MODEL", "gemma3:4b-it-q4_K_M")

    try:
        result = await rag_service.chat(
            question=message,
            messages=formatted_messages,
            dataset_id=dataset_id,
            model_id=model_id,
            ollama_url=ollama_url,
            ollama_model=ollama_model,
        )
        return {
            "response": result["answer"],
            "sources": result.get("sources", []),
            "categories": result.get("categories", []),
            "method": result.get("method", "unknown"),
        }
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"RAG chat failed, falling back to rules: {e}")

    try:
        dataset_info = None
        column_details = None
        sample_rows = None

        if dataset_id and dataset_id in datasets:
            df = datasets[dataset_id]["df"]
            dataset_info = data_processor.get_quick_stats(df)
            dataset_info["name"] = datasets[dataset_id].get("name", "unknown")
            column_details = data_processor.get_column_info(df)
            try:
                preview_df = df.head(5).fillna("null")
                sample_rows = preview_df.to_dict(orient="records")
                for row in sample_rows:
                    for k, v in row.items():
                        if isinstance(v, (np.integer,)):
                            row[k] = int(v)
                        elif isinstance(v, (np.floating,)):
                            row[k] = float(v)
                        elif isinstance(v, np.bool_):
                            row[k] = bool(v)
            except Exception as ex:
                import logging
                logging.getLogger(__name__).debug(f"Failed to build sample rows: {ex}")
                sample_rows = None

        recent_experiments = experiment_service.list_experiments(db)[:5]
        copilot = AICopilot()
        response = copilot.generate_response(
            message=message,
            dataset_info=dataset_info,
            column_details=column_details,
            sample_rows=sample_rows,
            experiments=recent_experiments,
        )
        return {"response": response, "sources": [], "categories": [], "method": "rule_based"}
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Copilot error: {e}")
        return {"response": "I encountered an internal error. Please try again later.", "sources": [], "categories": [], "method": "error"}


@router.post("/documents")
async def upload_document(file: UploadFile = File(...), dataset_id: str = Query(default=None),
                          db: Session = Depends(get_db)):
    """Upload and index a PDF document for RAG"""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    content = await file.read()
    max_size = 10 * 1024 * 1024
    if len(content) > max_size:
        raise HTTPException(status_code=400, detail="File size exceeds 10MB limit")

    try:
        result = rag_service.ingest_document(content, file.filename, dataset_id)
        return {
            "message": f"Document '{file.filename}' ingested successfully",
            "filename": result["filename"],
            "pages": result["pages"],
            "chunks": result["chunks_stored"],
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Document upload failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to process document")


@router.get("/documents")
async def list_documents(db: Session = Depends(get_db)):
    """List all indexed documents"""
    docs = rag_service.list_documents()
    return {"documents": docs}


@router.delete("/documents/{filename}")
async def delete_document(filename: str):
    """Delete a document from the vector store"""
    deleted = rag_service.delete_document(filename)
    if deleted == 0:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"message": f"Deleted {deleted} chunks for '{filename}'"}
