"""
RAG Service — Orchestration for document ingestion, retrieval, and generation.
"""

import os
import tempfile
from backend.core.rag.processor import process_pdf as _process_pdf
from backend.core.rag.retriever import retrieve as _retrieve, list_documents as _list_docs, delete_document as _delete_doc
from backend.core.rag.generator import generate_answer as _generate_answer
from backend.core.copilot_context import build_full_context
from backend.core.query_router import classify_query, needs_document_context, needs_datapilot_context


def _get_chroma_path() -> str:
    from backend.config import settings
    path = os.path.join(str(settings.STORAGE_DIR), "vectorstore")
    os.makedirs(path, exist_ok=True)
    return path


def _get_collection_name() -> str:
    return "datapilot_docs"


def ingest_document(file_content: bytes, filename: str, dataset_id: str = None) -> dict:
    if not filename.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are supported")

    chroma_path = _get_chroma_path()
    collection_name = _get_collection_name()

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(file_content)
        tmp_path = tmp.name

    try:
        result = _process_pdf(tmp_path, chroma_path, collection_name)
    finally:
        os.unlink(tmp_path)

    result["dataset_id"] = dataset_id
    return result


def retrieve_context(query: str, top_k: int = 5) -> list[dict]:
    chroma_path = _get_chroma_path()
    collection_name = _get_collection_name()
    return _retrieve(query, chroma_path, collection_name, top_k)


def list_documents() -> list[dict]:
    chroma_path = _get_chroma_path()
    collection_name = _get_collection_name()
    return _list_docs(chroma_path, collection_name)


def delete_document(filename: str) -> int:
    chroma_path = _get_chroma_path()
    collection_name = _get_collection_name()
    return _delete_doc(filename, chroma_path, collection_name)


async def chat(question: str, messages: list = None, dataset_id: str = None,
               model_id: str = None, ollama_url: str = None, ollama_model: str = None) -> dict:
    from backend.config import settings

    ollama_url = ollama_url or "http://localhost:11434/api/generate"
    ollama_model = ollama_model or "gemma3:4b-it-q4_K_M"

    categories = classify_query(question)

    document_chunks = []
    if needs_document_context(categories):
        document_chunks = retrieve_context(question, top_k=5)

    datapilot_context = ""
    if needs_datapilot_context(categories):
        datapilot_context = build_full_context(dataset_id, model_id)

    if not document_chunks and not datapilot_context:
        datapilot_context = build_full_context(dataset_id, model_id)

    result = await _generate_answer(
        question=question,
        document_chunks=document_chunks,
        datapilot_context=datapilot_context,
        messages=messages or [],
        ollama_url=ollama_url,
        ollama_model=ollama_model,
    )

    result["categories"] = categories
    return result
