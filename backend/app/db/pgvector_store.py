"""Vector store on Postgres + pgvector (used with Neon).

Same public functions and return shapes as the Chroma backend in
``chroma_integration.py``, so retrieval, BM25 and the agent tools are unchanged.
Search is exact (no ANN index): every query is scoped by ``user_id`` and
usually ``doc_ids``, so only a small slice of rows is scanned.
"""

import json
import threading
from typing import Any, Dict, List, Optional

from pgvector.sqlalchemy import Vector
from sqlalchemy import Column, Index, Integer, String, Text, delete, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import declarative_base

from app.db.postgres import engine

# Output size of the embedding model in app/embedding.py (BAAI/bge-small-en-v1.5).
# Change this together with EMBEDDING_MODEL, and re-ingest documents.
EMBEDDING_DIM = 384

Base = declarative_base()


class ChunkRecord(Base):
    __tablename__ = "document_chunks"

    collection = Column(String(100), primary_key=True)
    id = Column(String(128), primary_key=True)  # f"{doc_id}_{chunk_index}"
    doc_id = Column(String(36), nullable=False)
    user_id = Column(String(36), nullable=False)
    chunk_index = Column(Integer, nullable=False, default=0)
    chunk_type = Column(String(40), nullable=False, default="unknown")
    page_number = Column(Integer, nullable=False, default=0)
    bbox = Column(Text, nullable=False, default="[]")  # JSON string
    meta_json = Column(Text, nullable=False, default="{}")  # JSON string
    content = Column(Text, nullable=False)
    embedding = Column(Vector(EMBEDDING_DIM), nullable=False)

    __table_args__ = (
        Index("ix_document_chunks_scope", "collection", "user_id", "doc_id"),
    )


_schema_ready = False
_schema_lock = threading.Lock()


def ensure_schema() -> None:
    """Enable the pgvector extension and create the chunk table (idempotent)."""
    global _schema_ready
    if _schema_ready:
        return
    with _schema_lock:
        if _schema_ready:
            return
        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        Base.metadata.create_all(bind=engine)
        _schema_ready = True


def _scope(
    collection_name: str, user_id: str, doc_ids: Optional[List[str]] = None
) -> list:
    """Multi-tenant filter: always limited to one user's rows."""
    clauses = [
        ChunkRecord.collection == collection_name,
        ChunkRecord.user_id == str(user_id),
    ]
    if doc_ids:
        clauses.append(ChunkRecord.doc_id.in_([str(d) for d in doc_ids]))
    return clauses


_CHUNK_COLUMNS = (
    ChunkRecord.id,
    ChunkRecord.doc_id,
    ChunkRecord.chunk_type,
    ChunkRecord.page_number,
    ChunkRecord.bbox,
    ChunkRecord.meta_json,
    ChunkRecord.content,
)


def _row_to_chunk(row: Any, score: Optional[float] = None) -> Dict[str, Any]:
    """Same dict shape as chroma_integration._format_chunk."""
    item: Dict[str, Any] = {
        "id": row.id,
        "doc_id": row.doc_id,
        "chunk_type": row.chunk_type,
        "page_number": row.page_number,
        "bbox": json.loads(row.bbox or "[]"),
        "metadata": json.loads(row.meta_json or "{}"),
        "content": row.content,
    }
    if score is not None:
        item["score"] = score
    return item


def upsert_chunks(
    chunks: List[Dict[str, Any]],
    embeddings: List[List[float]],
    doc_id: str,
    user_id: str,
    collection_name: str,
    batch_size: int = 100,
) -> int:
    if len(chunks) != len(embeddings):
        raise ValueError(
            f"chunks ({len(chunks)}) and embeddings ({len(embeddings)}) length mismatch"
        )
    if not chunks:
        return 0

    ensure_schema()
    total = len(chunks)

    for start in range(0, total, batch_size):
        rows = []
        for offset, (chunk, emb) in enumerate(
            zip(chunks[start : start + batch_size], embeddings[start : start + batch_size])
        ):
            vector = [float(x) for x in emb]
            if len(vector) != EMBEDDING_DIM:
                raise ValueError(
                    f"Embedding has {len(vector)} dimensions, expected {EMBEDDING_DIM}."
                )
            index = start + offset
            rows.append(
                {
                    "collection": collection_name,
                    "id": f"{doc_id}_{index}",
                    "doc_id": str(doc_id),
                    "user_id": str(user_id),
                    "chunk_index": index,
                    "chunk_type": str(chunk.get("type", "unknown")),
                    "page_number": int(chunk.get("page_number", 0)),
                    "bbox": json.dumps(chunk.get("bbox", [])),
                    "meta_json": json.dumps(chunk.get("metadata", {}), default=str),
                    # Postgres text columns cannot hold NUL characters
                    "content": str(chunk["content"]).replace("\x00", ""),
                    "embedding": vector,
                }
            )

        stmt = pg_insert(ChunkRecord).values(rows)
        stmt = stmt.on_conflict_do_update(
            index_elements=["collection", "id"],
            set_={
                name: stmt.excluded[name]
                for name in (
                    "doc_id",
                    "user_id",
                    "chunk_index",
                    "chunk_type",
                    "page_number",
                    "bbox",
                    "meta_json",
                    "content",
                    "embedding",
                )
            },
        )
        with engine.begin() as conn:
            conn.execute(stmt)

    return total


def query_chunks(
    query_embedding: List[float],
    user_id: str,
    doc_ids: Optional[List[str]],
    top_k: int,
    collection_name: str,
) -> List[Dict[str, Any]]:
    ensure_schema()
    distance = ChunkRecord.embedding.cosine_distance(
        [float(x) for x in query_embedding]
    )
    stmt = (
        select(*_CHUNK_COLUMNS, distance.label("distance"))
        .where(*_scope(collection_name, user_id, doc_ids))
        .order_by(distance)
        .limit(top_k)
    )
    with engine.connect() as conn:
        rows = conn.execute(stmt).all()
    return [_row_to_chunk(r, score=round(1.0 - float(r.distance), 4)) for r in rows]


def fetch_chunks_by_filter(
    user_id: str,
    doc_ids: Optional[List[str]],
    collection_name: str,
) -> List[Dict[str, Any]]:
    ensure_schema()
    stmt = (
        select(*_CHUNK_COLUMNS)
        .where(*_scope(collection_name, user_id, doc_ids))
        .order_by(ChunkRecord.doc_id, ChunkRecord.chunk_index)
    )
    with engine.connect() as conn:
        rows = conn.execute(stmt).all()
    return [_row_to_chunk(r) for r in rows]


def fetch_chunks_by_page(
    user_id: str,
    page_number: int,
    doc_ids: Optional[List[str]],
    collection_name: str,
) -> List[Dict[str, Any]]:
    ensure_schema()
    stmt = (
        select(*_CHUNK_COLUMNS)
        .where(
            *_scope(collection_name, user_id, doc_ids),
            ChunkRecord.page_number == int(page_number),
        )
        .order_by(ChunkRecord.doc_id, ChunkRecord.chunk_index)
    )
    with engine.connect() as conn:
        rows = conn.execute(stmt).all()
    return [_row_to_chunk(r) for r in rows]


def delete_document_chunks(doc_id: str, user_id: str, collection_name: str) -> None:
    ensure_schema()
    stmt = delete(ChunkRecord).where(
        ChunkRecord.collection == collection_name,
        ChunkRecord.user_id == str(user_id),
        ChunkRecord.doc_id == str(doc_id),
    )
    with engine.begin() as conn:
        conn.execute(stmt)
