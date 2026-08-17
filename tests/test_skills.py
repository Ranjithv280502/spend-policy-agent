"""Tests for RAGAS/DeepEval skill wrappers and structured output."""

from skills.deepeval_metrics import DeepEvalMetrics
from skills.ragas_eval import RagasEval
from skills.spend_decision import SpendDecision
from skills.structured_output import parse_with_retry


def test_ragas_faithfulness_requires_cited_chunk():
    """Faithfulness is 1 only when the cited clause appears in retrieval."""
    ragas = RagasEval()
    chunks = [{"clause_id": "POL-MEAL-01", "content": "Individual meals capped at $75"}]
    assert ragas.score("POL-MEAL-01", chunks, "meal").faithfulness == 1.0
    assert ragas.score("POL-SOFT-03", chunks, "software").faithfulness == 0.0


def test_deepeval_decision_and_citation():
    """Custom DeepEval metrics score exact decision match and clause shape."""
    m = DeepEvalMetrics({"POL-MEAL-01"})
    ok = m.score("approve", "approve", "POL-MEAL-01")
    assert ok.decision_correctness == 1.0
    assert ok.citation_compliance == 1.0
    bad = m.score("approve", "deny", "not-a-clause")
    assert bad.decision_correctness == 0.0
    assert bad.citation_compliance == 0.0


def test_structured_output_parse():
    """Pydantic spend schema parses fenced JSON."""
    raw = '```json\n{"decision":"escalate","cited_clause":"POL-GEN-04","confidence":0.9,"amount":640,"human_gate_required":true}\n```'
    d = parse_with_retry(SpendDecision, raw)
    assert d.decision == "escalate"
    assert d.human_gate_required
