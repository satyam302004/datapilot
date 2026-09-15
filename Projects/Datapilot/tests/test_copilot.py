"""
Tests for AI Copilot — RAG, context fusion, query routing, document management.
"""

import numpy as np
import pandas as pd
import pytest
from unittest.mock import patch, MagicMock

from backend.core.rag.embedder import embed_query, embed_documents
from backend.core.rag.processor import extract_text_from_pdf, _split_text, chunk_text
from backend.core.rag.retriever import list_documents, delete_document
from backend.core.rag.generator import (
    _extractive_answer, _filter_supported_claims, _claim_supported_by_chunk,
    format_history, get_format_instruction, build_context_sections,
    _line_is_noise, _extract_keywords,
)
from backend.core.copilot_context import (
    build_dataset_context, build_eda_context, build_model_context,
    build_full_context,
)
from backend.core.query_router import classify_query, needs_document_context, needs_datapilot_context


# ------------------------------------------------------------------
# Query routing
# ------------------------------------------------------------------

def test_route_document_query():
    cats = classify_query("What does the PDF say about policy?")
    assert "DOCUMENT" in cats


def test_route_dataset_query():
    cats = classify_query("How many missing values are there?")
    assert "DATASET" in cats


def test_route_model_query():
    cats = classify_query("What is the model accuracy?")
    assert "MODEL" in cats


def test_route_xai_query():
    cats = classify_query("Why did the model classify this as high risk?")
    assert "XAI" in cats


def test_route_decision_query():
    cats = classify_query("What should we do about these predictions?")
    assert "DECISION" in cats


def test_route_general_query():
    cats = classify_query("hello")
    assert "GENERAL" in cats


def test_route_mixed_query():
    cats = classify_query("According to the PDF, why is accuracy important?")
    assert "DOCUMENT" in cats


def test_needs_document_context():
    assert needs_document_context(["DOCUMENT"]) is True
    assert needs_document_context(["DATASET"]) is False


def test_needs_datapilot_context():
    assert needs_datapilot_context(["DATASET"]) is True
    assert needs_datapilot_context(["XAI"]) is True
    assert needs_datapilot_context(["DOCUMENT"]) is False


# ------------------------------------------------------------------
# Context fusion
# ------------------------------------------------------------------

def test_build_dataset_context():
    from backend.stores import datasets
    df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
    datasets["test_ds"] = {"df": df, "name": "test_dataset"}
    ctx = build_dataset_context("test_ds")
    assert "test_dataset" in ctx
    assert "3" in ctx
    del datasets["test_ds"]


def test_build_dataset_context_missing():
    ctx = build_dataset_context("nonexistent")
    assert ctx == ""


def test_build_eda_context():
    from backend.stores import datasets
    rng = np.random.RandomState(42)
    df = pd.DataFrame({"x": rng.randn(50), "y": rng.randn(50)})
    datasets["test_eda"] = {"df": df, "name": "test"}
    ctx = build_eda_context("test_eda")
    assert "EDA Summary" in ctx
    del datasets["test_eda"]


def test_build_model_context_empty():
    ctx = build_model_context()
    assert "No trained models" in ctx or "Trained models" in ctx


def test_build_full_context_empty():
    ctx = build_full_context()
    assert isinstance(ctx, str)


# ------------------------------------------------------------------
# RAG Processor — chunking
# ------------------------------------------------------------------

def test_split_text_short():
    result = _split_text("Hello world", 1000, 200)
    assert len(result) == 1
    assert result[0] == "Hello world"


def test_split_text_long():
    text = "This is a sentence. " * 200
    result = _split_text(text, 500, 100)
    assert len(result) > 1


def test_chunk_text():
    pages = [{"page": 1, "text": "Hello world. " * 50, "source": "test.pdf"}]
    chunks = chunk_text(pages)
    assert len(chunks) > 0
    assert chunks[0]["metadata"]["source"] == "test.pdf"
    assert chunks[0]["metadata"]["page"] == 1


def test_extract_text_from_pdf():
    import fitz
    import tempfile
    import os
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Hello World Test PDF")
    path = os.path.join(tempfile.gettempdir(), "test_extract.pdf")
    doc.save(path)
    doc.close()
    try:
        pages = extract_text_from_pdf(path)
        assert len(pages) >= 1
        assert "Hello World" in pages[0]["text"]
    finally:
        os.unlink(path)


# ------------------------------------------------------------------
# RAG Generator — grounding
# ------------------------------------------------------------------

def test_extractive_answer():
    chunks = [{"text": "The model accuracy is 95%. Precision is 93%.", "metadata": {}}]
    result = _extractive_answer("What is the accuracy?", chunks)
    assert "95%" in result or "accuracy" in result.lower()


def test_extractive_answer_no_match():
    chunks = [{"text": "The weather is sunny today.", "metadata": {}}]
    result = _extractive_answer("What is the model accuracy?", chunks)
    assert result == ""


def test_claim_supported():
    assert _claim_supported_by_chunk("The accuracy is 95%", "The model accuracy is 95%") is True
    assert _claim_supported_by_chunk("The accuracy is 99%", "The weather is sunny") is False


def test_filter_supported_claims():
    chunks = [{"text": "The accuracy is 95%. The model uses random forest."}]
    answer = "The accuracy is 95%. The model uses neural networks. It is very fast."
    filtered = _filter_supported_claims(answer, chunks)
    assert "95%" in filtered


def test_line_is_noise():
    assert _line_is_noise("") is True
    assert _line_is_noise("Page 1/5") is True
    assert _line_is_noise("print(x)") is True
    assert _line_is_noise("This is a normal sentence about the model.") is False


def test_extract_keywords():
    kw = _extract_keywords("What is the model accuracy?")
    assert "model" in kw
    assert "accuracy" in kw


def test_format_history():
    msgs = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]
    result = format_history(msgs)
    assert "User: hi" in result
    assert "Assistant: hello" in result


def test_format_history_empty():
    assert "No previous" in format_history([])


def test_get_format_instruction_list():
    instr = get_format_instruction("Give me point wise answers")
    assert "numbered list" in instr.lower()


def test_get_format_instruction_brief():
    instr = get_format_instruction("Give a brief answer")
    assert "briefly" in instr.lower() or "short" in instr.lower()


def test_build_context_sections_document():
    chunks = [{"text": "Hello", "metadata": {"source": "test.pdf", "page": 1}}]
    result = build_context_sections(chunks, "")
    assert "DOCUMENT CONTEXT" in result
    assert "test.pdf" in result


def test_build_context_sections_datapilot():
    result = build_context_sections([], "Dataset: iris\nRows: 150")
    assert "DATAPILOT CONTEXT" in result
    assert "iris" in result


# ------------------------------------------------------------------
# Document management
# ------------------------------------------------------------------

def test_list_documents_empty():
    import tempfile
    tmpdir = tempfile.mkdtemp()
    try:
        docs = list_documents(tmpdir, "nonexistent")
        assert isinstance(docs, list)
    finally:
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)


def test_delete_document_nonexistent():
    import tempfile
    tmpdir = tempfile.mkdtemp()
    try:
        deleted = delete_document("nonexistent.pdf", tmpdir, "test")
        assert deleted == 0
    finally:
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)


# ------------------------------------------------------------------
# RAG Retriever integration
# ------------------------------------------------------------------

def test_retrieve_empty_store():
    import tempfile
    tmpdir = tempfile.mkdtemp()
    try:
        from backend.core.rag.retriever import retrieve
        results = retrieve("test query", tmpdir, "test_collection", top_k=3)
        assert isinstance(results, list)
        assert len(results) == 0
    finally:
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)
