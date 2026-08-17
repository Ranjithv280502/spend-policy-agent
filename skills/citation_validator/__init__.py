"""Reject outputs that do not cite a known handbook clause ID."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class CitationResult:
    """Result of checking a cited clause against the handbook index."""

    valid: bool
    cited: str
    reason: str


CLAUSE_RE = re.compile(r"\bPOL-[A-Z]+-\d{2}\b", re.I)


class CitationValidator:
    """Fail closed when a decision is missing a matching policy clause ID."""

    def __init__(self, known_ids: set[str] | None = None):
        self.known_ids = {i.upper() for i in (known_ids or set())}

    def extract(self, text: str) -> list[str]:
        """Return clause IDs found in free text."""
        return [m.group(0).upper() for m in CLAUSE_RE.finditer(text or "")]

    def validate(self, cited_clause: str) -> CitationResult:
        """Reject empty, malformed, or unknown clause IDs."""
        cited = (cited_clause or "").strip().upper()
        if not cited:
            return CitationResult(valid=False, cited="", reason="missing cited_clause")
        if not CLAUSE_RE.fullmatch(cited):
            return CitationResult(valid=False, cited=cited, reason="cited_clause is not a POL-XXX-NN id")
        if self.known_ids and cited not in self.known_ids:
            return CitationResult(valid=False, cited=cited, reason=f"unknown clause {cited}")
        return CitationResult(valid=True, cited=cited, reason="ok")
