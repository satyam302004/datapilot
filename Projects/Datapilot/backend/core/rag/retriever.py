"""
RAG Retriever — ChromaDB similarity search.

Ported from CLEANchatbot with configurable parameters.
"""

from backend.core.rag.embedder import embed_query


def get_collection(chroma_path: str, collection_name: str):
    import chromadb  # deferred: see embedder.get_embeddings for why
    client = chromadb.PersistentClient(path=chroma_path)
    return client.get_or_create_collection(name=collection_name)


def retrieve(query: str, chroma_path: str, collection_name: str, top_k: int = 5) -> list[dict]:
    collection = get_collection(chroma_path, collection_name)
    query_embedding = embed_query(query)

    results = collection.query(query_embeddings=[query_embedding], n_results=top_k)

    chunks = []
    if results["documents"] and results["documents"][0]:
        for i, doc in enumerate(results["documents"][0]):
            chunks.append({
                "text": doc,
                "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                "score": results["distances"][0][i] if results["distances"] else 0,
            })
    return chunks


def list_documents(chroma_path: str, collection_name: str) -> list[dict]:
    collection = get_collection(chroma_path, collection_name)
    all_data = collection.get()
    seen = {}
    if all_data and all_data["metadatas"]:
        for meta in all_data["metadatas"]:
            source = meta.get("source", "unknown")
            if source not in seen:
                seen[source] = {"filename": source, "pages": set(), "chunks": 0}
            seen[source]["pages"].add(meta.get("page", 0))
            seen[source]["chunks"] += 1
    return [
        {"filename": k, "pages": len(v["pages"]), "chunks": v["chunks"]}
        for k, v in seen.items()
    ]


def delete_document(filename: str, chroma_path: str, collection_name: str) -> int:
    collection = get_collection(chroma_path, collection_name)
    all_data = collection.get()
    ids_to_delete = []
    if all_data and all_data["ids"]:
        for i, meta in enumerate(all_data["metadatas"]):
            if meta.get("source") == filename:
                ids_to_delete.append(all_data["ids"][i])
    if ids_to_delete:
        collection.delete(ids=ids_to_delete)
    return len(ids_to_delete)
