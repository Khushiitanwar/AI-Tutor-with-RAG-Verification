"""Lightweight retrieval: chunk PDF text and rank chunks by query term overlap (no extra deps)."""

from __future__ import annotations

import re
from typing import Iterable

CHUNK_SIZE = 1400
CHUNK_OVERLAP = 200
TOP_K_CHUNKS = 8
MAX_RAG_CONTEXT_CHARS = 28_000
MIN_QUERY_TERM_LEN = 2


def _normalize_words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > MIN_QUERY_TERM_LEN]


def _iter_chunks(text: str) -> Iterable[str]:
    text = (text or "").strip()
    if not text:
        return
    start = 0
    n = len(text)
    while start < n:
        end = min(start + CHUNK_SIZE, n)
        yield text[start:end]
        if end >= n:
            break
        start = max(0, end - CHUNK_OVERLAP)


def retrieve_rag_context(kb_docs: list, query: str) -> str:
    """
    Return a markdown block of the most relevant excerpts from kb_docs for this query.
    kb_docs items: {"name": str, "text": str}
    """
    if not kb_docs:
        return ""
    q = (query or "").strip()
    q_terms = set(_normalize_words(q)) if q else set()

    scored: list[tuple[int, str, str]] = []
    for d in kb_docs:
        name = d.get("name") or "document"
        body = d.get("text") or ""
        for chunk in _iter_chunks(body):
            chunk_l = chunk.lower()
            score = 0
            if q_terms:
                c_terms = set(_normalize_words(chunk))
                score = len(q_terms & c_terms)
                # light phrase boost: contiguous substring of the question
                if len(q) >= 12:
                    frag = q.lower()[:80].strip()
                    if frag and frag in chunk_l:
                        score += 3
            scored.append((score, name, chunk))

    scored.sort(key=lambda x: (-x[0], x[1]))
    picked: list[tuple[str, str]] = []
    seen_signatures: set[tuple[str, str, int]] = set()
    total_len = 0

    # Prefer chunks with signal; if all scores are 0, take breadth from the start of each doc
    if scored and scored[0][0] == 0:
        for d in kb_docs:
            name = d.get("name") or "document"
            body = (d.get("text") or "")[: CHUNK_SIZE * 2]
            if body.strip():
                picked.append((name, body.strip()))
                total_len += len(body)
                if total_len >= MAX_RAG_CONTEXT_CHARS or len(picked) >= TOP_K_CHUNKS:
                    break
    else:
        for score, name, chunk in scored:
            if score <= 0 and picked:
                break
            sig = (name, chunk[:120], len(chunk))
            if sig in seen_signatures:
                continue
            seen_signatures.add(sig)
            picked.append((name, chunk))
            total_len += len(chunk)
            if len(picked) >= TOP_K_CHUNKS or total_len >= MAX_RAG_CONTEXT_CHARS:
                break

    if not picked:
        return ""

    parts = []
    for name, chunk in picked:
        parts.append(f"### {name}\n{chunk}")
    out = "\n\n".join(parts)
    if len(out) > MAX_RAG_CONTEXT_CHARS:
        out = out[:MAX_RAG_CONTEXT_CHARS] + "\n\n[...retrieval truncated...]"
    return out
