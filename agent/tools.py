"""In-process tool bus (default) with optional live MCP stdio calls."""

from __future__ import annotations

import json
import uuid
from typing import Any

from agent.settings import get_settings
from servers.github_escalation.server import create_review_issue
from servers.postgres_spend.db import SpendDB
from skills.policy_retrieval import PolicyRetriever


class ToolBus:
    """Intake, retrieve, escalate, and audit tools used by graph nodes."""

    def __init__(self, db: SpendDB | None = None, retriever: PolicyRetriever | None = None):
        settings = get_settings()
        self.db = db or SpendDB()
        handbook = settings.project_root / "data" / "handbook" / "spend-policy-handbook.md"
        self.retriever = retriever or PolicyRetriever(handbook)

    def get_request(self, request_id: str) -> dict[str, Any]:
        """Load an expense_requests row (Postgres MCP equivalent)."""
        row = self.db.get_expense(request_id)
        if not row:
            raise KeyError(f"expense_requests missing {request_id}")
        return row

    def retrieve(self, query: str, k: int = 5) -> list[dict[str, Any]]:
        """Hybrid policy retrieval (rag-hybrid-mcp equivalent)."""
        return self.retriever.search(query, k=k)

    def get_clause(self, clause_id: str) -> dict[str, Any] | None:
        """Fetch one handbook clause by ID."""
        return self.retriever.get_clause(clause_id)

    def create_issue(self, title: str, body: str, request_id: str) -> str:
        """Open a GitHub review issue (GitHub MCP equivalent)."""
        raw = create_review_issue(title=title, body=body, request_id=request_id)
        data = json.loads(raw)
        return str(data.get("url", ""))

    def write_audit(self, request_id: str, decision: dict[str, Any]) -> str:
        """Persist decision_log via the Postgres MCP equivalent."""
        log_id = str(uuid.uuid4())
        self.db.write_decision(
            {
                "id": log_id,
                "request_id": request_id,
                **decision,
            }
        )
        return log_id
