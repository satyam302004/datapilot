"""
RAG Service — Orchestration for document ingestion, retrieval, and generation.

chat() implements the Phase 1A context-aware Copilot flow:

    question → route_query(...)          # GENERAL / DATASET / DOCUMENT / MODEL
                                         # XAI / DECISION / MIXED
              → build only relevant context sections
              → deterministic limitation when required context is missing
              → generate_answer(..., mode=general | grounded | mixed)
              → {answer, sources, categories, mode, hints, method}
"""

import logging
import os
import tempfile

from backend.config import settings
from backend.core.rag.processor import process_pdf as _process_pdf
from backend.core.rag.retriever import (
    retrieve as _retrieve,
    list_documents as _list_docs,
    delete_document as _delete_doc,
)
from backend.core.rag.generator import (
    generate_answer as _generate_answer,
    LIMITATION_TEXT as _LIMITATION_TEXT,
)
from backend.core.copilot_context import (
    build_dataset_context,
    build_eda_context,
    build_model_context,
    build_xai_context,
    build_decision_context,
    build_selection_context,
    dataset_available,
)
from backend.core.query_router import route_query

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# User-facing limitation messages (no internal details)
# ---------------------------------------------------------------------------

_DATASET_ABSENT = (
    "I don't currently have a dataset available for this question. "
    "Please load a dataset first."
)
_DATASET_GONE = (
    "The selected dataset is no longer available in memory. "
    "Please reload or re-upload it."
)
_MODEL_MISSING = (
    "I don't have an active trained model yet. "
    "Run a model training or comparison first."
)
_XAI_MISSING = (
    "I don't have an active trained model yet. Run a model training or "
    "comparison first — then I can explain its predictions."
)
_DECISION_MISSING = (
    "I don't have model or decision results yet. Train a model first, then "
    "I can help with risk analysis and recommendations."
)
_DOCS_NONE = (
    "I don't have any uploaded documents indexed yet. Upload a PDF document "
    "first, then ask me questions about its contents."
)
_DOCS_NO_MATCH = (
    "I couldn't find a relevant passage in your uploaded documents for this "
    "question. Try rephrasing, or ask about a specific section or page."
)
_DOCS_ERROR = (
    "I couldn't retrieve information from the uploaded documents. "
    "Please try again."
)

# --- Model-selection prompt addendums ---------------------------------------
_SELECTION_GENERAL_INSTRUCTION = (
    "Model-selection question (GENERAL, no user-specific dataset loaded):\n"
    "- State that there is no single universally best model — the choice depends on "
    "classification vs regression, dataset size, categorical/numerical features, "
    "interpretability, training speed, and accuracy/performance requirements.\n"
    "- Give common candidates: for classification — Logistic Regression, Random "
    "Forest, Gradient Boosting/XGBoost, SVM; for regression — Linear/Ridge/Lasso, "
    "Random Forest, Gradient Boosting/XGBoost, and other regression models.\n"
    "- Do NOT claim one model is universally best.\n"
    "- If no dataset context is present, mention that loading their dataset lets "
    "DataPilot detect the problem type and compare models on their actual data."
)

_SELECTION_GROUNDED_INSTRUCTION = (
    "Model-selection question about the USER's data:\n"
    "- Use the provided dataset/experiment context; state the problem type only if "
    "the context provides it — never invent classification vs regression.\n"
    "- Explain which available models are applicable to that problem type.\n"
    "- If experiment metrics are provided, ANSWER FROM THEM: name the models "
    "compared, the metric used, the winning metric value, and why that metric "
    "matters for this problem type. Do not default to a static 'recommended' "
    "model (e.g. Random Forest) — the recommendation must be supported by the "
    "context.\n"
    "- Even if the dataset itself is not loaded right now, if experiment results "
    "in the context are relevant, answer from them and add that loading the "
    "dataset would allow a more tailored recommendation. Do NOT reply with the "
    "limitation message when usable experiment context is present."
)


def _dedupe(items: list) -> list:
    return list(dict.fromkeys(items))


def _limitation(text: str, tags: list, mode: str, hints: list) -> dict:
    return {
        "answer": text,
        "sources": [],
        "categories": tags,
        "mode": mode,
        "hints": _dedupe(hints),
        "method": "limitation",
    }


# ---------------------------------------------------------------------------
# Document ingestion / retrieval (unchanged from CLEANchatbot pipeline)
# ---------------------------------------------------------------------------

def _get_chroma_path() -> str:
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
    return _retrieve(query, _get_chroma_path(), _get_collection_name(), top_k)


def list_documents() -> list[dict]:
    return _list_docs(_get_chroma_path(), _get_collection_name())


def delete_document(document_id: str) -> dict:
    return _delete_doc(document_id, _get_chroma_path(), _get_collection_name())


# ---------------------------------------------------------------------------
# Context-aware chat
# ---------------------------------------------------------------------------

async def chat(
    question: str,
    messages: list[dict] | None = None,
    dataset_id: str | None = None,
    model_id: str | None = None,
    experiments: list[dict] | None = None,
    ollama_url: str | None = None,
    ollama_model: str | None = None,
) -> dict:
    ollama_url = ollama_url or settings.OLLAMA_BASE_URL
    ollama_model = ollama_model or settings.OLLAMA_MODEL
    messages = messages or []
    experiments = list(experiments or [])

    # --- routing ----------------------------------------------------------
    route = route_query(question, history=messages)
    tags = route["categories"]
    mode = route["mode"]
    families = route["families"]
    intents = route["intents"]
    primary = route["primary"]
    hints: list[str] = []
    is_selection = "MODEL_SELECTION" in tags

    # --- DOCUMENT context -------------------------------------------------
    document_chunks: list[dict] = []
    if "DOCUMENT" in families:
        try:
            docs = list_documents()
        except Exception as e:
            logger.warning("Document listing failed: %s", e)
            return _limitation(_DOCS_ERROR, tags, mode, hints + ["documents_retrieval_error"])

        if not docs:
            hints.append("documents_none")
            if primary == "DOCUMENT":
                return _limitation(_DOCS_NONE, tags, mode, hints)

        try:
            document_chunks = retrieve_context(question, top_k=settings.RAG_TOP_K)
        except Exception as e:
            logger.warning("Document retrieval failed: %s", e)
            return _limitation(_DOCS_ERROR, tags, mode, hints + ["documents_retrieval_error"])

        if docs and not document_chunks and primary == "DOCUMENT":
            return _limitation(_DOCS_NO_MATCH, tags, mode, hints)

    # --- DATASET context --------------------------------------------------
    sections: list[str] = []
    dataset_state = "absent"  # absent | gone | ok

    want_dataset = "DATASET" in families or any(
        f in families for f in ("MODEL", "XAI", "DECISION")
    )
    if want_dataset:
        if not dataset_id:
            dataset_state = "absent"
        elif dataset_available(dataset_id):
            dataset_state = "ok"
            ds = build_dataset_context(dataset_id)
            if ds:
                sections.append(ds)
            eda = build_eda_context(dataset_id)
            if eda:
                sections.append(eda)
        else:
            dataset_state = "gone"
            hints.append("dataset_not_in_memory")

    if "DATASET" in intents:
        if dataset_state == "absent":
            hints.append("dataset_none")
            return _limitation(_DATASET_ABSENT, tags, mode, hints)
        if dataset_state == "gone":
            return _limitation(_DATASET_GONE, tags, mode, hints)
    elif "DATASET" in families and dataset_state == "absent":
        hints.append("dataset_none")

    # --- MODEL / XAI / DECISION context ----------------------------------
    has_model_info = bool(experiments) or bool(model_id)
    want_model = any(f in families for f in ("MODEL", "XAI", "DECISION"))
    if want_model:
        model_ctx = build_model_context(model_id=model_id, experiments=experiments)
        if model_ctx:
            sections.append(model_ctx)
        if not has_model_info:
            hints.append("model_none")

    # Selection questions can fall back to dataset-aware answers (a loaded
    # dataset is enough context to discuss applicable models). Only a question
    # that REQUIRES experiment results with no context at all is a limitation.
    if "MODEL" in intents and not has_model_info and not (
        is_selection and dataset_state == "ok"
    ):
        return _limitation(_MODEL_MISSING, tags, mode, hints)

    if is_selection and dataset_state == "ok" and "DATASET" in families:
        sel_ctx = build_selection_context(dataset_id, experiments)
        if sel_ctx:
            sections.append(sel_ctx)

    if "XAI" in families:
        xai_id = model_id or (experiments[0].get("model_id") if experiments else None)
        xai_ctx = build_xai_context(xai_id) if xai_id else ""
        if xai_ctx:
            sections.append(xai_ctx)
        else:
            sections.append(
                "Model explanation (SHAP): not available for the active model yet. "
                "Run a model explanation to generate it."
            )
            hints.append("xai_none")
            if "XAI" in intents and not has_model_info:
                return _limitation(_XAI_MISSING, tags, mode, hints)

    if "DECISION" in families:
        sections.append(build_decision_context(model_id=model_id, experiments=experiments))
        if "DECISION" in intents and not has_model_info:
            return _limitation(_DECISION_MISSING, tags, mode, hints)

    # --- assemble ---------------------------------------------------------
    datapilot_context = "\n\n".join(sections) if sections else ""

    missing_notes: list[str] = []
    if "DATASET" in families and dataset_state == "absent" and "DATASET" not in intents:
        missing_notes.append("Load a dataset first for dataset-specific answers.")
    if "DOCUMENT" in families and not document_chunks and "documents_none" in hints:
        missing_notes.append("Upload a document to answer from your files.")
    if "XAI" in families and "xai_none" in hints:
        missing_notes.append("Run a model explanation (Explainability) first to get prediction reasons.")

    limitation = _LIMITATION_TEXT
    if missing_notes:
        limitation = limitation + " " + " ".join(missing_notes)

    extra_instruction = ""
    if "MODEL_SELECTION_GENERAL" in tags:
        extra_instruction = _SELECTION_GENERAL_INSTRUCTION
    elif is_selection:
        extra_instruction = _SELECTION_GROUNDED_INSTRUCTION

    result = await _generate_answer(
        question=question,
        document_chunks=document_chunks,
        datapilot_context=datapilot_context,
        messages=messages,
        ollama_url=ollama_url,
        ollama_model=ollama_model,
        mode=mode,
        limitation=limitation,
        extra_instruction=extra_instruction,
    )
    result["categories"] = tags
    result["mode"] = mode
    result["hints"] = _dedupe(hints)
    return result
