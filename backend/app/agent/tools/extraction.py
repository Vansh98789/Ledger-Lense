from typing import Any, Dict, List, Optional

from langchain_core.tools import tool

from app.db.chroma_intergration import DEFAULT_COLLECTION, _format_chunk, get_collection
from app.observability.tracer import observe


def make_retrieval_tools(
    user_id: str,
    doc_ids: Optional[List[str]],
    collected_chunks: Dict[str, Dict[str, Any]],
    vector_k: int = 15,
    bm25_k: int = 15,
    top_k: int = 5,
    collection_name: str = DEFAULT_COLLECTION,
) -> list:
    """Create user-scoped retrieval and page-lookup tools for a single agent run."""

    @tool
    @observe(name="tool_search_financial_docs")
    def search_financial_docs(query: str) -> str:
        """Search uploaded financial documents using hybrid dense + BM25 search and cross-encoder reranking.
        Use concise, specific financial search queries (e.g., 'Tesla Q3 2024 total revenue' or 'Q3 2023 operating income')."""
        from app.retrieval import retrieve

        chunks = retrieve(
            query=query,
            user_id=user_id,
            doc_ids=doc_ids,
            vector_k=vector_k,
            bm25_k=bm25_k,
            top_k=top_k,
            collection_name=collection_name,
        )
        if not chunks:
            return (
                "No matching chunks found for this query. "
                "Try rephrasing with alternative financial terms or check a specific page."
            )

        lines: List[str] = []
        for c in chunks:
            cid = str(c.get("id") or "")
            if cid and cid not in collected_chunks:
                collected_chunks[cid] = c
            score = c.get("rerank_score")
            score_str = f"{score:.3f}" if isinstance(score, (int, float)) else "n/a"
            lines.append(
                f"[id={cid} | page={c.get('page_number', 0)} | type={c.get('chunk_type', 'unknown')} | score={score_str}]\n"
                f"{c.get('content', '')}"
            )
        return "\n\n---\n\n".join(lines)

    @tool
    @observe(name="tool_get_document_page")
    def get_document_page(page_number: int) -> str:
        """Fetch all chunks from a specific page number of the selected financial document(s).
        Use this when a retrieved table is split across chunks, lacks column headers/units, or references another page."""
        collection = get_collection(collection_name)
        filters: List[Dict[str, Any]] = [
            {"user_id": str(user_id)},
            {"page_number": int(page_number)},
        ]
        if doc_ids:
            filters.append({"doc_id": {"$in": [str(d) for d in doc_ids]}})

        res = collection.get(where={"$and": filters})
        ids = res.get("ids") or []
        docs = res.get("documents") or []
        metas = res.get("metadatas") or []

        if not ids:
            return f"No content found on page {page_number}."

        lines: List[str] = []
        for cid, content, meta in zip(ids, docs, metas):
            chunk = _format_chunk(cid, content, meta or {})
            if cid not in collected_chunks:
                collected_chunks[cid] = chunk
            lines.append(
                f"[id={cid} | page={chunk.get('page_number', page_number)} | type={chunk.get('chunk_type', 'unknown')}]\n"
                f"{chunk.get('content', '')}"
            )
        return "\n\n---\n\n".join(lines)

    return [search_financial_docs, get_document_page]
