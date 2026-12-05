"""BM25 and hybrid retrieval with the vector store and embedder stubbed out."""

import pytest

from app.retrieval import bm25, hybrid

CHUNKS = [
    {"id": "c1", "content": "Total revenue was 25.2 billion dollars", "page_number": 3},
    {"id": "c2", "content": "Operating expenses increased due to headcount", "page_number": 4},
    {"id": "c3", "content": "Automotive gross margin declined", "page_number": 5},
]


@pytest.fixture()
def stub_chunks(monkeypatch):
    monkeypatch.setattr(bm25, "fetch_chunks_by_filter", lambda **_: [dict(c) for c in CHUNKS])


def test_tokenize_lowercases_and_strips_punctuation():
    assert bm25.tokenize("Revenue: $25.2B, YoY!") == ["revenue", "25", "2b", "yoy"]


def test_tokenize_empty_string():
    assert bm25.tokenize("") == []


def test_bm25_ranks_matching_chunk_first(stub_chunks):
    results = bm25.bm25_search("total revenue", user_id="u1")
    assert results[0]["id"] == "c1"
    assert results[0]["bm25_score"] > 0


def test_bm25_drops_zero_score_chunks(stub_chunks):
    results = bm25.bm25_search("revenue", user_id="u1")
    assert [r["id"] for r in results] == ["c1"]


def test_bm25_respects_top_k(stub_chunks):
    results = bm25.bm25_search("revenue expenses margin", user_id="u1", top_k=2)
    assert len(results) <= 2


def test_bm25_empty_query_returns_nothing(stub_chunks):
    assert bm25.bm25_search("!!!", user_id="u1") == []


def test_bm25_no_chunks_returns_nothing(monkeypatch):
    monkeypatch.setattr(bm25, "fetch_chunks_by_filter", lambda **_: [])
    assert bm25.bm25_search("revenue", user_id="u1") == []


def test_bm25_does_not_mutate_source_chunks(monkeypatch):
    source = [dict(c) for c in CHUNKS]
    monkeypatch.setattr(bm25, "fetch_chunks_by_filter", lambda **_: source)
    bm25.bm25_search("revenue", user_id="u1")
    assert all("bm25_score" not in c for c in source)


def _stub_hybrid(monkeypatch, vector_hits, bm25_hits):
    monkeypatch.setattr(hybrid, "embed_query", lambda q: [0.0])
    monkeypatch.setattr(hybrid, "query_chunks", lambda **_: vector_hits)
    monkeypatch.setattr(hybrid, "bm25_search", lambda **_: bm25_hits)


def test_hybrid_merges_overlapping_hit_and_records_both_sources(monkeypatch):
    _stub_hybrid(
        monkeypatch,
        vector_hits=[{"id": "c1", "content": "a", "score": 0.9}],
        bm25_hits=[{"id": "c1", "content": "a", "bm25_score": 4.2}],
    )
    results = hybrid.hybrid_search("q", user_id="u1")
    assert len(results) == 1
    assert results[0]["retrieval_sources"] == ["vector", "bm25"]
    assert results[0]["vector_score"] == 0.9
    assert results[0]["bm25_score"] == 4.2


def test_hybrid_keeps_hits_unique_to_each_retriever(monkeypatch):
    _stub_hybrid(
        monkeypatch,
        vector_hits=[{"id": "v1", "content": "a", "score": 0.8}],
        bm25_hits=[{"id": "b1", "content": "b", "bm25_score": 3.0}],
    )
    by_id = {r["id"]: r for r in hybrid.hybrid_search("q", user_id="u1")}
    assert by_id["v1"]["retrieval_sources"] == ["vector"]
    assert by_id["b1"]["retrieval_sources"] == ["bm25"]


def test_hybrid_with_no_hits_returns_empty(monkeypatch):
    _stub_hybrid(monkeypatch, vector_hits=[], bm25_hits=[])
    assert hybrid.hybrid_search("q", user_id="u1") == []
