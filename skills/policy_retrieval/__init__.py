"""Hybrid policy chunk retrieval over the spend handbook."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer


@dataclass
class PolicyChunk:
    """One handbook clause with searchable text."""

    clause_id: str
    title: str
    content: str
    page: str = ""


def _tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokens for BM25."""
    return re.findall(r"[a-z0-9]+", (text or "").lower())


class PolicyRetriever:
    """Dense TF-IDF + BM25 RRF fusion over clause-level chunks."""

    def __init__(self, handbook_path: Path | None = None):
        self.handbook_path = handbook_path or Path("data/handbook/spend-policy-handbook.md")
        self.chunks: list[PolicyChunk] = []
        self._bm25: BM25Okapi | None = None
        self._tfidf: TfidfVectorizer | None = None
        self._matrix = None
        self._load()

    def _load(self) -> None:
        """Parse POL-* headings into retrieval chunks."""
        text = self.handbook_path.read_text(encoding="utf-8") if self.handbook_path.exists() else ""
        current_page = ""
        parts = re.split(r"(?=^## POL-[A-Z]+-\d{2})", text, flags=re.M)
        for part in parts:
            page_m = re.search(r"# Page \d+[^\n]*", part)
            if page_m:
                current_page = page_m.group(0)
            m = re.match(r"## (POL-[A-Z]+-\d{2})[ \t]*(.*)", part.strip())
            if not m:
                continue
            clause_id, title = m.group(1), m.group(2).strip()
            self.chunks.append(PolicyChunk(clause_id=clause_id, title=title, content=part.strip(), page=current_page))
        if not self.chunks:
            return
        docs = [c.content for c in self.chunks]
        self._bm25 = BM25Okapi([_tokenize(d) for d in docs])
        self._tfidf = TfidfVectorizer(max_features=4096, stop_words="english")
        self._matrix = self._tfidf.fit_transform(docs)

    def known_ids(self) -> set[str]:
        """Return the set of clause IDs in the handbook."""
        return {c.clause_id.upper() for c in self.chunks}

    def get_clause(self, clause_id: str) -> dict[str, Any] | None:
        """Fetch a single clause by ID."""
        wanted = (clause_id or "").upper()
        for chunk in self.chunks:
            if chunk.clause_id.upper() == wanted:
                return {"clause_id": chunk.clause_id, "title": chunk.title, "content": chunk.content, "page": chunk.page}
        return None

    def search(self, query: str, k: int = 5) -> list[dict[str, Any]]:
        """Hybrid RRF search returning ranked chunks with clause IDs."""
        if not self.chunks or self._bm25 is None or self._tfidf is None:
            return []
        tokens = _tokenize(query)
        bm25_scores = np.array(self._bm25.get_scores(tokens))
        qvec = self._tfidf.transform([query])
        dense_scores = (self._matrix @ qvec.T).toarray().ravel()
        rrf: dict[int, float] = {}
        for rank, idx in enumerate(np.argsort(dense_scores)[::-1]):
            rrf[int(idx)] = rrf.get(int(idx), 0.0) + 1.0 / (60 + rank + 1)
        for rank, idx in enumerate(np.argsort(bm25_scores)[::-1]):
            rrf[int(idx)] = rrf.get(int(idx), 0.0) + 1.0 / (60 + rank + 1)
        ranked = sorted(rrf.items(), key=lambda x: x[1], reverse=True)[:k]
        out = []
        for idx, score in ranked:
            chunk = self.chunks[idx]
            out.append(
                {
                    "clause_id": chunk.clause_id,
                    "title": chunk.title,
                    "content": chunk.content,
                    "score": float(score),
                    "page": chunk.page,
                }
            )
        return out


def chunks_to_json(rows: list[dict[str, Any]]) -> str:
    """Serialize retrieval hits for MCP tool responses."""
    return json.dumps({"backend": "hybrid", "results": rows})
