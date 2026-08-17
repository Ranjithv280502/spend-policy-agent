"""DeepEval-style decision correctness and citation-compliance metrics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from skills.citation_validator import CitationValidator


@dataclass
class DeepEvalScores:
    """Per-example DeepEval custom metric scores."""

    decision_correctness: float
    citation_compliance: float
    predicted: str
    ground_truth: str
    cited_clause: str


class DecisionCorrectnessMetric:
    """1.0 if approve/deny/escalate matches ground truth, else 0.0."""

    def score(self, predicted: str, ground_truth: str) -> float:
        """Exact-match decision correctness."""
        return 1.0 if (predicted or "").lower() == (ground_truth or "").lower() else 0.0


class CitationComplianceMetric:
    """1.0 if cited_clause is a known handbook ID."""

    def __init__(self, known_ids: set[str] | None = None):
        self.validator = CitationValidator(known_ids)

    def score(self, cited_clause: str) -> float:
        """Citation-compliance check used as a custom DeepEval metric."""
        return 1.0 if self.validator.validate(cited_clause).valid else 0.0


class DeepEvalMetrics:
    """Bundle decision correctness and citation compliance."""

    def __init__(self, known_ids: set[str] | None = None):
        self.decision = DecisionCorrectnessMetric()
        self.citation = CitationComplianceMetric(known_ids)

    def score(self, predicted: str, ground_truth: str, cited_clause: str) -> DeepEvalScores:
        """Score one agent output against labels."""
        try:
            import deepeval  # noqa: F401

            _ = deepeval
        except Exception:
            pass
        return DeepEvalScores(
            decision_correctness=self.decision.score(predicted, ground_truth),
            citation_compliance=self.citation.score(cited_clause),
            predicted=predicted,
            ground_truth=ground_truth,
            cited_clause=cited_clause,
        )


def aggregate(scores: list[DeepEvalScores]) -> dict[str, float]:
    """Mean DeepEval custom scores across an eval set."""
    if not scores:
        return {"decision_accuracy": 0.0, "citation_compliance": 0.0}
    return {
        "decision_accuracy": round(sum(s.decision_correctness for s in scores) / len(scores), 4),
        "citation_compliance": round(sum(s.citation_compliance for s in scores) / len(scores), 4),
    }
