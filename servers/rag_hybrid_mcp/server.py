"""rag-hybrid-mcp — BM25 + TF-IDF RRF over the spend policy handbook."""

from __future__ import annotations

import json
from pathlib import Path

from skills.policy_retrieval import PolicyRetriever
from servers.shared import create_mcp

mcp = create_mcp("rag-hybrid-mcp")
_retriever = PolicyRetriever(Path("data/handbook/spend-policy-handbook.md"))


@mcp.tool()
def search(query: str, k: int = 5) -> str:
    """Hybrid search of policy clauses; returns chunks with clause IDs."""
    hits = _retriever.search(query, k=k)
    return json.dumps({"backend": "hybrid", "results": hits})


@mcp.tool()
def get_clause(clause_id: str) -> str:
    """Fetch a full handbook clause by POL-XXX-NN id."""
    row = _retriever.get_clause(clause_id)
    if not row:
        return json.dumps({"error": f"unknown clause {clause_id}"})
    return json.dumps(row)


def main() -> None:
    """Run rag-hybrid-mcp over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
