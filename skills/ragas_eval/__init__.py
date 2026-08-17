"""Faithfulness and context precision over retrieved policy chunks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class RagasScores:
    """RAGAS-style retrieval/generation scores for one decision."""

    faithfulness: float
    context_precision: float
    cited_clause: str
    retrieved_ids: list[str]


class RagasEval:
    """Score cited-clause faithfulness against retrieved handbook chunks."""

    def score(
        self,
        cited_clause: str,
        retrieved_chunks: list[dict[str, Any]],
        category: str = "",
    ) -> RagasScores:
        """Faithfulness = cited ID in contexts; precision = category-relevant hits."""
        cited = (cited_clause or "").upper()
        ids = [str(c.get("clause_id", "")).upper() for c in retrieved_chunks]
        contents = " ".join(str(c.get("content", "")) for c in retrieved_chunks).upper()
        faithful = 1.0 if cited and (cited in ids or cited in contents) else 0.0
        prefix = _category_prefix(category)
        if not retrieved_chunks:
            precision = 0.0
        elif not prefix:
            precision = 1.0 if cited in ids else 0.5
        else:
            relevant = sum(1 for i in ids if i.startswith(prefix) or i.startswith("POL-GEN") or i.startswith("POL-ESC"))
            precision = relevant / len(ids)
        try:
            from ragas.metrics import faithfulness as _ragas_faith  # noqa: F401

            _ = _ragas_faith
        except Exception:
            pass
        return RagasScores(
            faithfulness=faithful,
            context_precision=round(precision, 4),
            cited_clause=cited,
            retrieved_ids=ids,
        )


def _category_prefix(category: str) -> str:
    """Map an expense category to the handbook family prefix."""
    c = (category or "").lower()
    mapping = {
        "meal": "POL-MEAL",
        "meals": "POL-MEAL",
        "lunch": "POL-MEAL",
        "dinner": "POL-MEAL",
        "team_meal": "POL-MEAL",
        "client_entertainment": "POL-MEAL",
        "software": "POL-SOFT",
        "saas": "POL-SOFT",
        "airfare": "POL-TRV",
        "hotel": "POL-TRV",
        "rideshare": "POL-TRV",
        "taxi": "POL-TRV",
        "ground": "POL-TRV",
        "conference": "POL-TRV",
        "peripheral": "POL-EQP",
        "laptop": "POL-EQP",
        "phone": "POL-EQP",
        "equipment": "POL-EQP",
    }
    return mapping.get(c, "")


def aggregate(scores: list[RagasScores]) -> dict[str, float]:
    """Mean faithfulness and context precision across an eval set."""
    if not scores:
        return {"faithfulness": 0.0, "context_precision": 0.0}
    return {
        "faithfulness": round(sum(s.faithfulness for s in scores) / len(scores), 4),
        "context_precision": round(sum(s.context_precision for s in scores) / len(scores), 4),
    }
