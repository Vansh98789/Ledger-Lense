from typing import Any, Dict, List, Optional

from app.db.chroma_intergration import DEFAULT_COLLECTION
from app.observability.tracer import langfuse_context, observe
from app.retrieval.hybrid import hybrid_search
from app.retrieval.reranker import rerank_chunks


@observe(name="hybrid_retrieval")
def retrieve(
    query: str,
    user_id: str,
    doc_ids: Optional[List[str]] = None,
    vector_k: int = 15,
    bm25_k: int = 15,
    top_k: int = 5,
    collection_name: str = DEFAULT_COLLECTION,
) -> List[Dict[str, Any]]:

    candidates = hybrid_search(
        query=query,
        user_id=user_id,
        doc_ids=doc_ids,
        vector_k=vector_k,
        bm25_k=bm25_k,
        collection_name=collection_name,
    )
    return rerank_chunks(query=query, chunks=candidates, top_k=top_k)


@observe(name="financial_qa_query")
def answer_question(
    query: str,
    user_id: str,
    doc_ids: Optional[List[str]] = None,
    summary: Optional[str] = None,
    history: Optional[List[Dict[str, str]]] = None,
    vector_k: int = 15,
    bm25_k: int = 15,
    top_k: int = 5,
    collection_name: str = DEFAULT_COLLECTION,
    prompt_version: str = "v1",
) -> Dict[str, Any]:
    from app.agent.agent import run_agent

    langfuse_context.update_current_trace(
        user_id=user_id,
        tags=["rag", "agent", "financial_qa", prompt_version],
        metadata={
            "doc_ids": doc_ids or [],
            "prompt_version": prompt_version,
            "has_history": bool(history),
        },
    )

    return run_agent(
        query=query,
        user_id=user_id,
        doc_ids=doc_ids,
        summary=summary,
        history=history,
        vector_k=vector_k,
        bm25_k=bm25_k,
        top_k=top_k,
        collection_name=collection_name,
        prompt_version=prompt_version,
    )
