"""
RAG Embedder — Sentence Transformers embedding service.

Ported from CLEANchatbot with singleton model loading.
"""

_model = None
_MODEL_NAME = "all-MiniLM-L6-v2"


def get_embeddings():
    # Deferred import: sentence_transformers pulls in torch, which is
    # heavy enough that importing it at process startup (via the normal
    # module-import chain) can blow a memory-constrained deploy's RAM
    # before the app even binds its port. Only pay that cost on first
    # actual RAG use.
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(_MODEL_NAME)
    return _model


def embed_query(text: str) -> list[float]:
    return get_embeddings().encode(text).tolist()


def embed_documents(texts: list[str]) -> list[list[float]]:
    return get_embeddings().encode(texts).tolist()
