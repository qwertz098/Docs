"""Semantic full text search: text in chunks, embeddings from a local model (OpenAI-compatible /v1/embeddings, e.g.
llama.cpp with Qwen3-Embedding-0.6B, Apache-2.0), cosine similarity. Vectors are float32 bytes in the database, compared in
memory with numpy; enough for small and mid-size archives. PostgreSQL with pgvector can replace the comparison later.
Hybrid search fuses word and meaning hits by reciprocal rank."""
import httpx
import numpy as np
from sqlalchemy import delete, select

from . import models as m
from .config import settings

CHUNK = 900
OVERLAP = 150
_cache: dict = {"key": None, "ids": None, "matrix": None}


def available() -> bool:
    return bool(settings.embed_url)


def chunks(text: str) -> list[str]:
    text = " ".join((text or "").split())
    if not text:
        return []
    out, i = [], 0
    while i < len(text):
        piece = text[i:i + CHUNK]
        if i + CHUNK < len(text):
            cut = piece.rfind(". ")
            if cut > CHUNK // 2:
                piece = piece[:cut + 1]
        out.append(piece)
        i += max(len(piece) - OVERLAP, 1)
    return out[:200]


def embed(texts: list[str]) -> np.ndarray:
    r = httpx.post(settings.embed_url.rstrip("/") + "/v1/embeddings", json={"model": settings.embed_model, "input": texts}, timeout=300)
    r.raise_for_status()
    data = sorted(r.json()["data"], key=lambda x: x["index"])
    vecs = np.array([d["embedding"] for d in data], dtype=np.float32)
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    return vecs / np.where(norms == 0, 1, norms)


def index_document(session, doc: m.Document) -> str | None:
    """Renew the chunks of one document. Returns a note on failure (the document is stored anyway)."""
    if not available():
        return None
    session.execute(delete(m.Chunk).where(m.Chunk.document_id == doc.id))
    parts = chunks(f"{doc.title}. {doc.text or ''}")
    if not parts:
        return None
    try:
        vecs = []
        for i in range(0, len(parts), 32):
            vecs.extend(embed(parts[i:i + 32]))
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        return f"Embeddings not available: {exc}"
    for n, (t, v) in enumerate(zip(parts, vecs)):
        session.add(m.Chunk(document_id=doc.id, n=n, text=t, vector=v.astype(np.float32).tobytes(), model=settings.embed_model))
    _cache["key"] = None
    return None


def _matrix(session):
    key = id(session.get_bind()), session.scalar(select(m.Chunk.id).order_by(m.Chunk.id.desc()).limit(1)), session.query(m.Chunk).count()
    if _cache["key"] != key:
        rows = session.execute(select(m.Chunk.document_id, m.Chunk.vector, m.Chunk.text)).all()
        _cache.update(key=key, ids=[(r[0], r[2]) for r in rows],
                      matrix=np.vstack([np.frombuffer(r[1], dtype=np.float32) for r in rows]) if rows else None)
    return _cache["ids"], _cache["matrix"]


def search(session, q: str, limit: int = 50) -> list[tuple[str, str]]:
    """[(document_id, best matching chunk)] by meaning, best first."""
    if not available() or not q.strip():
        return []
    ids, mat = _matrix(session)
    if mat is None:
        return []
    try:
        qv = embed([q])[0]
    except (httpx.HTTPError, KeyError, ValueError):
        return []
    scores = mat @ qv
    best: dict[str, tuple[float, str]] = {}
    for i in np.argsort(-scores)[: limit * 5]:
        doc_id, text = ids[i]
        if doc_id not in best:
            best[doc_id] = (float(scores[i]), text)
    ranked = sorted(best.items(), key=lambda x: -x[1][0])[:limit]
    return [(doc_id, text[:240]) for doc_id, (_, text) in ranked]


def fuse(word_hits: list[tuple[str, str]], meaning_hits: list[tuple[str, str]], k: int = 60) -> list[tuple[str, str]]:
    """Reciprocal rank fusion of both result lists."""
    score: dict[str, float] = {}
    snippet: dict[str, str] = {}
    for hits in (word_hits, meaning_hits):
        for rank, (doc_id, snip) in enumerate(hits):
            score[doc_id] = score.get(doc_id, 0.0) + 1.0 / (k + rank + 1)
            snippet.setdefault(doc_id, snip)
    return [(d, snippet[d]) for d in sorted(score, key=lambda d: -score[d])]
