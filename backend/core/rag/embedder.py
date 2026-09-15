"""
RAG Embedder — Sentence Transformers embedding service.

Ported from CLEANchatbot with singleton model loading.
"""

from sentence_transformers import SentenceTransformer

_model = None
_MODEL_NAME = "all-MiniLM-L6-v2"


def get_embeddings() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(_MODEL_NAME)
    return _model


def embed_query(text: str) -> list[float]:
    return get_embeddings().encode(text).tolist()


def embed_documents(texts: list[str]) -> list[list[float]]:
    return get_embeddings().encode(texts).tolist()
