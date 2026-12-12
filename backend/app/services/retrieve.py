from ..config import settings
from .ingest import get_collection, get_embedder


def retrieve(query: str, k: int = 0, category: str = "") -> list[dict]:
    """Embed query and retrieve top-k closest chunks from ChromaDB."""
    collection = get_collection()
    total = collection.count()
    if total == 0:
        return []

    k = min(k or settings.top_k, total)
    embedder = get_embedder()
    vec = embedder.encode([query], normalize_embeddings=True).tolist()

    res = collection.query(
        query_embeddings=vec,
        n_results=k,
        where={"category": category} if category else None,
    )
    if not res or not res.get("ids") or not res["ids"][0]:
        return []

    return [
        {
            "id": res["ids"][0][i],
            "text": res["documents"][0][i],
            "meta": res["metadatas"][0][i],
            "distance": res["distances"][0][i],
        }
        for i in range(len(res["ids"][0]))
    ]
