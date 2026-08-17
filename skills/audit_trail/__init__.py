"""Append-only provenance log for spend decisions and ReAct steps."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class AuditEntry:
    """One append-only audit event."""

    timestamp: str
    agent: str
    event: str
    detail: dict[str, Any] = field(default_factory=dict)


class AuditTrail:
    """JSONL audit trail with optional in-memory buffer for tests."""

    def __init__(self, log_path: Path | None = None):
        self.log_path = log_path or Path("eval/results/audit.jsonl")
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._entries: list[AuditEntry] = []

    def record(self, agent: str, event: str, **detail: Any) -> None:
        """Append one event to memory and to the JSONL file."""
        entry = AuditEntry(
            timestamp=datetime.now(timezone.utc).isoformat(),
            agent=agent,
            event=event,
            detail=detail,
        )
        self._entries.append(entry)
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(entry), default=str) + "\n")

    @property
    def entries(self) -> list[AuditEntry]:
        """Return a copy of in-memory entries."""
        return list(self._entries)
