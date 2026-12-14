"""
RAG Processor — PDF ingestion, chunking, and ChromaDB storage.

Ported from CLEANchatbot with configurable paths and metadata enrichment.
"""

import os
import re
import pymupdf
from backend.core.rag.embedder import get_embeddings

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200


def extract_text_from_pdf(pdf_path: str) -> list[dict]:
    pages = []
    doc = pymupdf.open(pdf_path)
    for page_num, page in enumerate(doc):
        text = page.get_text().strip()
        if text:
            pages.append({
                "page": page_num + 1,
                "text": text,
                "source": os.path.basename(pdf_path),
            })
    doc.close()
    return pages


def _split_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    if len(text) <= chunk_size:
        return [text]

    separators = ["\n\n", "\n", ". ", " ", ""]

    def _split_recursive(text: str, seps: list[str]) -> list[str]:
        if len(text) <= chunk_size:
            return [text.strip()] if text.strip() else []
        if not seps:
            return [text.strip()] if text.strip() else []

        sep = seps[0]
        remaining_seps = seps[1:]
        parts = text.split(sep)
        current = ""
        result = []

        for part in parts:
            test = current + sep + part if current else part
            if len(test) <= chunk_size:
                current = test
            else:
                if current.strip():
                    if len(current) > chunk_size:
                        result.extend(_split_recursive(current, remaining_seps))
                    else:
                        result.append(current.strip())
                current = part

        if current.strip():
            if len(current) > chunk_size:
                result.extend(_split_recursive(current, remaining_seps))
            else:
                result.append(current.strip())
        return result

    raw_chunks = _split_recursive(text, separators)

    if chunk_overlap > 0 and len(raw_chunks) > 1:
        overlapped = [raw_chunks[0]]
        for i in range(1, len(raw_chunks)):
            prev_text = raw_chunks[i - 1]
            overlap_text = prev_text[-chunk_overlap:] if len(prev_text) > chunk_overlap else prev_text
            overlapped.append(overlap_text + " " + raw_chunks[i])
        return overlapped

    return raw_chunks


def chunk_text(pages: list[dict]) -> list[dict]:
    chunks = []
    for page in pages:
        split_docs = _split_text(page["text"], CHUNK_SIZE, CHUNK_OVERLAP)
        for i, chunk in enumerate(split_docs):
            chunks.append({
                "text": chunk,
                "metadata": {
                    "source": page["source"],
                    "page": page["page"],
                    "chunk": i,
                },
            })
    return chunks


def store_in_chromadb(chunks: list[dict], chroma_path: str, collection_name: str) -> int:
    import chromadb  # deferred: see embedder.get_embeddings for why
    client = chromadb.PersistentClient(path=chroma_path)
    collection = client.get_or_create_collection(name=collection_name)
    embedder = get_embeddings()

    texts = [c["text"] for c in chunks]
    metadatas = [c["metadata"] for c in chunks]
    ids = [f"{m['source']}_p{m['page']}_c{m['chunk']}" for m in metadatas]

    existing = collection.get(ids=ids)
    if existing["ids"]:
        new_ids = [id for id in ids if id not in existing["ids"]]
        if not new_ids:
            return 0
        idx_map = {id: i for i, id in enumerate(ids)}
        texts = [texts[idx_map[id]] for id in new_ids]
        metadatas = [metadatas[idx_map[id]] for id in new_ids]
        ids = new_ids

    embeddings = embedder.encode(texts).tolist()
    collection.add(ids=ids, documents=texts, metadatas=metadatas, embeddings=embeddings)
    return len(ids)


def process_pdf(pdf_path: str, chroma_path: str, collection_name: str) -> dict:
    pages = extract_text_from_pdf(pdf_path)
    chunks = chunk_text(pages)
    stored = store_in_chromadb(chunks, chroma_path, collection_name)
    return {
        "filename": os.path.basename(pdf_path),
        "pages": len(pages),
        "chunks_created": len(chunks),
        "chunks_stored": stored,
    }
