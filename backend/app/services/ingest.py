from datetime import datetime, timezone
import re
from typing import Any
import chromadb
import pymupdf
from sentence_transformers import SentenceTransformer
from ..config import settings

_embedder: SentenceTransformer | None = None
_client: Any = None
_collection: Any = None


def get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(settings.embed_model)
    return _embedder


def get_collection():
    global _client, _collection
    if _collection is None:
        _client = chromadb.PersistentClient(path=settings.chroma_path)
        _collection = _client.get_or_create_collection(
            "career_kb", metadata={"hnsw:space": "cosine"}
        )
    return _collection


def extract_text(path: str) -> list[tuple[str, str]]:
    """Extract (section_label, text) pairs from a PDF, Markdown, or text file."""
    lower = path.lower()
    if lower.endswith(".pdf"):
        pdf = pymupdf.open(path)
        try:
            return [(f"p.{i + 1}", page.get_text()) for i, page in enumerate(pdf)]
        finally:
            pdf.close()

    with open(path, encoding="utf-8", errors="ignore") as f:
        content = f.read()

    if lower.endswith(".md"):
        # Split Markdown into logical sections for clearer citations (e.g., sec.1, sec.2)
        parts = re.split(r"(?m)^(?=#{1,3}\s+)", content)
        sections = [p.strip() for p in parts if p.strip()]
        if len(sections) > 1:
            return [(f"sec.{i + 1}", sec) for i, sec in enumerate(sections)]

    return [("full", content)]


def split_text(text: str, size: int = 0, overlap: int = 0) -> list[str]:
    """Split text into overlapping chunks, preferring sentence boundaries."""
    size = size or settings.chunk_size
    overlap = overlap or settings.chunk_overlap
    text = " ".join(text.split())  # normalise whitespace
    if not text:
        return []

    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):  # prefer to cut at a sentence end
            cut = text.rfind(". ", start, end)
            if cut > start + size // 2:
                end = cut + 1
        chunks.append(text[start:end].strip())
        if end == len(text):
            break
        start = max(end - overlap, start + 1)

    return [c for c in chunks if len(c) > 40]


def delete_doc_chunks(doc_id: str) -> None:
    """Remove all vector chunks belonging to doc_id."""
    collection = get_collection()
    collection.delete(where={"doc_id": doc_id})


def ingest(doc_id: str, title: str, category: str, path: str) -> int:
    """Extract, chunk, embed, and upsert document chunks into ChromaDB."""
    collection = get_collection()
    collection.delete(where={"doc_id": doc_id})  # remove stale chunks first

    ids, texts, metas = [], [], []
    uploaded_at = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    for section, text in extract_text(path):
        for chunk in split_text(text):
            ids.append(f"{doc_id}-{len(ids)}")
            texts.append(chunk)
            metas.append(
                {
                    "doc_id": doc_id,
                    "title": title,
                    "section": section,
                    "category": category,
                    "uploaded_at": uploaded_at,
                }
            )

    if not texts:
        return 0

    embedder = get_embedder()
    vectors = embedder.encode(texts, normalize_embeddings=True).tolist()
    collection.add(ids=ids, documents=texts, embeddings=vectors, metadatas=metas)
    return len(ids)
