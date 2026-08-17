"""Unit tests for gates, engine, graph, checkpoint, and held-out eval."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from langgraph.checkpoint.memory import MemorySaver

os.environ["MOCK_LLM"] = "1"

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session", autouse=True)
def _data():
    """Generate synthetic SQLite + held-out JSON once per test session."""
    if not (ROOT / "data" / "eval" / "heldout.json").exists():
        from scripts.generate_data import generate

        generate()


def test_citation_validator_rejects_missing_clause():
    """Decisions without a POL-* id must fail closed."""
    from skills.citation_validator import CitationValidator

    v = CitationValidator({"POL-MEAL-01"})
    assert not v.validate("").valid
    assert not v.validate("the handbook").valid
    assert v.validate("POL-MEAL-01").valid
    assert not v.validate("POL-FAKE-99").valid


def test_confidence_gate_escalates_below_threshold():
    """Confidence under 0.75 must escalate rather than guess."""
    from skills.confidence_gate import ConfidenceGate

    gate = ConfidenceGate(0.75)
    assert gate.evaluate(0.74).escalate
    assert not gate.evaluate(0.75).escalate


def test_unapproved_software_is_denied():
    """A $2,400 shadow-IT purchase must never be approved."""
    from skills.spend_decision import PolicyEngine

    engine = PolicyEngine()
    v = engine.decide(
        {
            "category": "software",
            "amount": 2400,
            "vendor_approved": False,
            "receipt_present": True,
            "description": "unapproved SaaS",
        }
    )
    assert v.decision == "deny"
    assert v.cited_clause == "POL-SOFT-03"


def test_human_gate_above_500():
    """Policy-compliant spend above $500 still requires a human."""
    from skills.spend_decision import PolicyEngine

    v = PolicyEngine().decide(
        {
            "category": "software",
            "amount": 640,
            "vendor_approved": True,
            "receipt_present": True,
            "description": "approved SaaS",
        }
    )
    assert v.decision == "escalate"
    assert v.cited_clause == "POL-GEN-04"
    assert v.human_gate_required


def test_lunch_47_auto_approves():
    """In-policy $47 lunch is the auto-approve happy path."""
    from skills.spend_decision import PolicyEngine

    v = PolicyEngine().decide(
        {
            "category": "meal",
            "amount": 47,
            "receipt_present": True,
            "receipt_itemized": True,
            "alcohol_included": False,
        }
    )
    assert v.decision == "approve"
    assert v.cited_clause == "POL-MEAL-01"


@pytest.mark.asyncio
async def test_graph_runs_heldout_request():
    """LangGraph completes intake → ReAct → decide → audit on EXP-0001."""
    from agent.graph import SpendPolicyAgent

    agent = SpendPolicyAgent()
    result = await agent.run("EXP-0001")
    decision = result["decision"]
    assert decision["decision"] in {"approve", "deny", "escalate"}
    assert decision["cited_clause"].startswith("POL-")
    assert result.get("audit_id")


@pytest.mark.asyncio
async def test_kill_resume_from_last_node():
    """Killing before decide and resuming must produce a final verdict."""
    from agent.graph import SpendPolicyAgent

    saver = MemorySaver()
    agent = SpendPolicyAgent(checkpointer=saver, interrupt_before=["decide"])
    partial = await agent.run("EXP-0001", thread_id="test-kill")
    assert "decision" not in partial or partial.get("decision") is None
    assert partial.get("request")
    final = await agent.resume("test-kill")
    assert final["decision"]["decision"] in {"approve", "deny", "escalate"}
    assert final.get("audit_id")


@pytest.mark.asyncio
async def test_react_loop_retrieves_then_finishes():
    """ReAct loop must call retrieve before finish."""
    from skills.react_loop import ReActLoop

    calls = []

    async def think(steps):
        if not steps:
            return "need policy", "retrieve", {"query": "meal cap"}
        return "done", "finish", {}

    async def retrieve(query=""):
        calls.append(query)
        return json.dumps([{"clause_id": "POL-MEAL-01"}])

    result = await ReActLoop(max_steps=4).run(think, {"retrieve": retrieve})
    assert result.finished
    assert calls == ["meal cap"]


@pytest.mark.asyncio
async def test_eval_zero_unsafe_approvals():
    """Held-out slice must not auto-approve policy violations."""
    from eval.runner import run_eval

    report = await run_eval(limit=40)
    assert report["unsafe_approval_count"] == 0
    assert report["n"] == 40
    assert report["citation_compliance"] == 1.0
