"""Postgres MCP — expense_requests intake and decision_log writes."""

from __future__ import annotations

import json
import uuid

from servers.postgres_spend.db import SpendDB
from servers.shared import create_mcp

mcp = create_mcp("postgres-spend")
_db = SpendDB()


@mcp.tool()
def get_expense_request(request_id: str) -> str:
    """Fetch one row from expense_requests by id."""
    row = _db.get_expense(request_id)
    if not row:
        return json.dumps({"error": f"not found: {request_id}"})
    return json.dumps(row)


@mcp.tool()
def list_expense_requests(limit: int = 20, split: str = "") -> str:
    """List expense_requests, optionally filtered by train/heldout split."""
    rows = _db.list_pending(limit=limit, split=split or None)
    return json.dumps({"count": len(rows), "results": rows})


@mcp.tool()
def write_decision_log(
    request_id: str,
    decision: str,
    cited_clause: str = "",
    confidence: float = 0.0,
    amount: float = 0.0,
    human_gate_required: bool = False,
    react_steps: int = 0,
    github_issue_url: str = "",
    reason: str = "",
    log_id: str = "",
) -> str:
    """Append a governed decision to decision_log."""
    entry = {
        "id": log_id or str(uuid.uuid4()),
        "request_id": request_id,
        "decision": decision,
        "cited_clause": cited_clause,
        "confidence": confidence,
        "amount": amount,
        "human_gate_required": human_gate_required,
        "react_steps": react_steps,
        "github_issue_url": github_issue_url or None,
        "reason": reason,
    }
    return json.dumps(_db.write_decision(entry))


def main() -> None:
    """Run the postgres-spend MCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
