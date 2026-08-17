"""SQLite/Postgres access used by the spend MCP server."""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any


def sqlite_path() -> Path:
    """Return the default SQLite file used when Postgres is not configured."""
    root = Path(os.environ.get("SPEND_POLICY_ROOT", os.getcwd()))
    return Path(os.environ.get("SPEND_SQLITE_PATH", root / "data" / "spend.sqlite"))


class SpendDB:
    """Thin SQL helper for expense_requests and decision_log."""

    def __init__(self, path: Path | None = None):
        self.path = path or sqlite_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure()

    def _connect(self) -> sqlite3.Connection:
        """Open a sqlite connection with row dicts."""
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure(self) -> None:
        """Create tables if this is a fresh database."""
        schema = (Path(__file__).resolve().parents[2] / "db" / "init.sql").read_text(encoding="utf-8")
        schema = schema.replace("DOUBLE PRECISION", "REAL").replace("TIMESTAMPTZ NOT NULL DEFAULT NOW()", "TEXT")
        schema = schema.replace("REFERENCES employees(id)", "")
        with self._connect() as conn:
            conn.executescript(schema)

    def upsert_employee(self, row: dict[str, Any]) -> None:
        """Insert or replace one employee."""
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO employees (id, name, department, level, manager_id) VALUES (?,?,?,?,?)",
                (row["id"], row["name"], row["department"], row["level"], row.get("manager_id")),
            )

    def upsert_expense(self, row: dict[str, Any]) -> None:
        """Insert or replace one expense request."""
        meta = row.get("metadata")
        if not isinstance(meta, str):
            meta = json.dumps(meta or {})
        with self._connect() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO expense_requests
                   (id, employee_id, category, merchant, amount, currency, expense_date,
                    submitted_days_after, receipt_present, receipt_itemized, alcohol_included,
                    alcohol_pct, vendor_approved, description, metadata, split, ground_truth)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    row["id"],
                    row["employee_id"],
                    row["category"],
                    row["merchant"],
                    row["amount"],
                    row.get("currency", "USD"),
                    row["expense_date"],
                    int(row.get("submitted_days_after") or 0),
                    int(bool(row.get("receipt_present"))),
                    int(bool(row.get("receipt_itemized"))),
                    int(bool(row.get("alcohol_included"))),
                    float(row.get("alcohol_pct") or 0),
                    int(bool(row.get("vendor_approved"))),
                    row.get("description", ""),
                    meta,
                    row.get("split", "train"),
                    row.get("ground_truth"),
                ),
            )

    def get_expense(self, request_id: str) -> dict[str, Any] | None:
        """Load one expense request by id."""
        with self._connect() as conn:
            cur = conn.execute("SELECT * FROM expense_requests WHERE id = ?", (request_id,))
            row = cur.fetchone()
        return _row_to_request(row) if row else None

    def list_pending(self, limit: int = 20, split: str | None = None) -> list[dict[str, Any]]:
        """List expense requests, optionally filtered by split."""
        sql = "SELECT * FROM expense_requests"
        params: list[Any] = []
        if split:
            sql += " WHERE split = ?"
            params.append(split)
        sql += " ORDER BY id LIMIT ?"
        params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [_row_to_request(r) for r in rows]

    def write_decision(self, entry: dict[str, Any]) -> dict[str, Any]:
        """Append a decision_log row."""
        with self._connect() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO decision_log
                   (id, request_id, decision, cited_clause, confidence, amount,
                    human_gate_required, react_steps, github_issue_url, reason, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,datetime('now'))""",
                (
                    entry["id"],
                    entry["request_id"],
                    entry["decision"],
                    entry.get("cited_clause"),
                    entry.get("confidence"),
                    entry.get("amount"),
                    int(bool(entry.get("human_gate_required"))),
                    int(entry.get("react_steps") or 0),
                    entry.get("github_issue_url"),
                    entry.get("reason"),
                ),
            )
        return {"ok": True, "id": entry["id"]}


def _row_to_request(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a sqlite row into the agent request dict."""
    d = dict(row)
    meta = d.get("metadata") or "{}"
    if isinstance(meta, str):
        try:
            d["metadata"] = json.loads(meta)
        except json.JSONDecodeError:
            d["metadata"] = {}
    for key in ("receipt_present", "receipt_itemized", "alcohol_included", "vendor_approved"):
        d[key] = bool(d.get(key))
    return d
