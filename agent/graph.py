"""LangGraph spend triage: intake → ReAct → cite → decide → audit."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from agent.settings import get_settings
from agent.tools import ToolBus
from skills.audit_trail import AuditTrail
from skills.citation_validator import CitationValidator
from skills.confidence_gate import ConfidenceGate
from skills.llm_adapter import llm_complete
from skills.react_loop import ReActLoop, ReActStep
from skills.spend_decision import PolicyEngine, SpendDecision


class SpendState(TypedDict, total=False):
    """Graph state for one expense request."""

    request_id: str
    request: dict[str, Any]
    react_steps: list[dict[str, Any]]
    retrieved: list[dict[str, Any]]
    proposed: dict[str, Any]
    decision: dict[str, Any]
    github_issue_url: str
    audit_id: str


def _load_prompt(name: str) -> str:
    """Read a prompt markdown file from prompts/."""
    return (Path(__file__).resolve().parent.parent / "prompts" / name).read_text(encoding="utf-8")


def build_query(request: dict[str, Any], attempt: int) -> str:
    """Build a retrieval query; later attempts add family keywords."""
    cat = str(request.get("category") or "")
    desc = str(request.get("description") or "")
    amount = request.get("amount")
    base = f"{cat} {desc} amount ${amount} receipt policy clause"
    extras = [
        "",
        f"{cat} cap reimbursement deny escalate POL",
        "human gate $500 alcohol software unapproved meal itemized",
    ]
    extra = extras[min(attempt, len(extras) - 1)]
    return f"{base} {extra}".strip()


class SpendPolicyAgent:
    """Governed ReAct agent that triages spend against the handbook."""

    def __init__(
        self,
        tools: ToolBus | None = None,
        audit: AuditTrail | None = None,
        checkpointer=None,
        interrupt_before: list[str] | None = None,
    ):
        settings = get_settings()
        self.tools = tools or ToolBus()
        self.audit = audit or AuditTrail()
        self.engine = PolicyEngine(settings.human_gate_amount, settings.confidence_threshold)
        self.citations = CitationValidator(self.tools.retriever.known_ids())
        self.gate = ConfidenceGate(settings.confidence_threshold)
        self.max_react = settings.max_react_steps
        self.human_gate_amount = settings.human_gate_amount
        self._graph = self._build(checkpointer, interrupt_before)

    def _build(self, checkpointer, interrupt_before: list[str] | None):
        """Compile intake → react → validate → decide → escalate? → audit."""
        graph = StateGraph(SpendState)
        graph.add_node("intake", self.intake_node)
        graph.add_node("react_policy", self.react_policy_node)
        graph.add_node("validate_citation", self.validate_citation_node)
        graph.add_node("decide", self.decide_node)
        graph.add_node("escalate", self.escalate_node)
        graph.add_node("write_audit", self.write_audit_node)
        graph.set_entry_point("intake")
        graph.add_edge("intake", "react_policy")
        graph.add_edge("react_policy", "validate_citation")
        graph.add_edge("validate_citation", "decide")
        graph.add_conditional_edges(
            "decide",
            self._route_after_decide,
            {"escalate": "escalate", "audit": "write_audit"},
        )
        graph.add_edge("escalate", "write_audit")
        graph.add_edge("write_audit", END)
        kwargs: dict[str, Any] = {}
        if checkpointer is not None:
            kwargs["checkpointer"] = checkpointer
        if interrupt_before:
            kwargs["interrupt_before"] = interrupt_before
        return graph.compile(**kwargs)

    def _route_after_decide(self, state: SpendState) -> str:
        """Send denials/approvals to audit; escalations open a GitHub issue first."""
        decision = (state.get("decision") or {}).get("decision")
        return "escalate" if decision == "escalate" else "audit"

    async def intake_node(self, state: SpendState) -> dict[str, Any]:
        """Fetch the expense_requests row for this run."""
        request = self.tools.get_request(state["request_id"])
        self.audit.record("spend-policy", "intake", request_id=state["request_id"], amount=request.get("amount"))
        return {"request": request}

    async def react_policy_node(self, state: SpendState) -> dict[str, Any]:
        """ReAct retrieve → observe chunks → re-query or proceed."""
        request = state["request"]
        retrieved: list[dict[str, Any]] = []
        loop = ReActLoop(max_steps=self.max_react)

        async def think(steps: list[ReActStep]) -> tuple[str, str, dict[str, Any]]:
            """Choose retrieve vs finish from observations or Nvidia."""
            from skills.llm_adapter import nvidia_configured

            if retrieved:
                return "Policy chunks retrieved; proceed to decide", "finish", {}
            if not nvidia_configured():
                attempt = len(steps)
                if attempt >= 2:
                    return "Enough evidence to decide", "finish", {}
                return "Need handbook chunks", "retrieve", {"query": build_query(request, attempt)}
            user = json.dumps(
                {
                    "request": {k: request.get(k) for k in ("id", "category", "amount", "description", "merchant")},
                    "observations": [s.observation[:800] for s in steps],
                }
            )
            raw = await llm_complete(_load_prompt("react.md"), user, json_mode=True)
            data = json.loads(raw) if raw.strip().startswith("{") else {"action": "retrieve", "action_input": {}}
            action = str(data.get("action", "retrieve"))
            action_input = dict(data.get("action_input") or {})
            if action.lower() in {"finish", "proceed", "decide"} and not retrieved:
                action = "retrieve"
                action_input = {"query": build_query(request, 0)}
            if action.lower() == "retrieve" and not action_input.get("query"):
                action_input["query"] = build_query(request, 0)
            return str(data.get("thought", "")), action, action_input

        async def retrieve_tool(query: str = "", **_: Any) -> str:
            """MCP rag-hybrid search used as the ReAct action."""
            nonlocal retrieved
            hits = self.tools.retrieve(query or build_query(request, 0), k=5)
            retrieved = hits
            compact = [{"clause_id": h["clause_id"], "title": h.get("title"), "score": h.get("score")} for h in hits]
            return json.dumps(compact)

        result = await loop.run(think, {"retrieve": retrieve_tool, "search": retrieve_tool})
        self.audit.record(
            "spend-policy",
            "react",
            request_id=state["request_id"],
            steps=len(result.steps),
            hit_limit=result.hit_limit,
            clauses=[h.get("clause_id") for h in retrieved],
        )
        return {
            "retrieved": retrieved,
            "react_steps": [
                {"thought": s.thought, "action": s.action, "observation": s.observation[:500]}
                for s in result.steps
            ],
        }

    async def validate_citation_node(self, state: SpendState) -> dict[str, Any]:
        """Propose a decision then reject it if the clause ID is missing/unknown."""
        request = state["request"]
        retrieved = state.get("retrieved") or []
        ids = [str(h.get("clause_id", "")) for h in retrieved]
        from skills.llm_adapter import nvidia_configured

        if not nvidia_configured():
            proposed = self.engine.decide(request, retrieved_clause_ids=None)
        else:
            proposed = await self._llm_propose(request, retrieved)
        check = self.citations.validate(proposed.cited_clause)
        if not check.valid:
            proposed = SpendDecision(
                decision="escalate",
                cited_clause="POL-ESC-01",
                confidence=min(proposed.confidence, 0.5),
                amount=float(request.get("amount") or 0),
                human_gate_required=False,
                reason=f"Citation validator: {check.reason}",
            )
        if ids and proposed.cited_clause not in ids and proposed.decision != "escalate":
            if proposed.cited_clause not in " ".join(ids):
                pass
        self.audit.record(
            "spend-policy",
            "citation",
            request_id=state["request_id"],
            cited=proposed.cited_clause,
            valid=check.valid,
        )
        return {"proposed": proposed.model_dump()}

    async def _llm_propose(self, request: dict[str, Any], retrieved: list[dict[str, Any]]) -> SpendDecision:
        """Ask Nvidia for a structured verdict, falling back to the rule engine."""
        user = json.dumps({"request": request, "chunks": retrieved[:5]}, default=str)
        raw = await llm_complete(_load_prompt("decide.md"), user, json_mode=True)
        try:
            data = json.loads(raw)
            return SpendDecision(
                decision=data.get("decision", "escalate"),
                cited_clause=data.get("cited_clause", "POL-ESC-03"),
                confidence=float(data.get("confidence", 0.5)),
                amount=float(request.get("amount") or 0),
                reason=str(data.get("reason", "")),
            )
        except Exception:
            return self.engine.decide(request)

    async def decide_node(self, state: SpendState) -> dict[str, Any]:
        """Apply confidence, human-amount, and unsafe-approval safety gates."""
        request = state["request"]
        proposed = SpendDecision.model_validate(state["proposed"])
        engine_verdict = self.engine.decide(request)
        conf = self.gate.evaluate(proposed.confidence)
        amount = float(request.get("amount") or 0)
        decision = proposed.decision
        clause = proposed.cited_clause
        reason = proposed.reason
        human = False
        if conf.escalate and decision != "deny":
            decision, clause, reason = "escalate", "POL-ESC-03", conf.reason
        if engine_verdict.decision == "deny" and decision == "approve":
            decision, clause, reason = "deny", engine_verdict.cited_clause, "safety override: would be an unsafe approval"
        if amount > self.human_gate_amount and decision == "approve":
            decision, clause, reason, human = "escalate", "POL-GEN-04", "human gate amount > $500", True
        if decision == "escalate" and amount > self.human_gate_amount:
            human = True
            if clause not in {"POL-GEN-04", "POL-SOFT-02", "POL-EQP-02", "POL-TRV-04", "POL-TRV-05"}:
                clause = "POL-GEN-04"
        final = SpendDecision(
            decision=decision,  # type: ignore[arg-type]
            cited_clause=clause,
            confidence=proposed.confidence if decision == proposed.decision else engine_verdict.confidence,
            amount=amount,
            human_gate_required=human,
            reason=reason,
            react_steps=len(state.get("react_steps") or []),
        )
        cite = self.citations.validate(final.cited_clause)
        if not cite.valid:
            final.decision = "escalate"  # type: ignore[assignment]
            final.cited_clause = "POL-ESC-01"
            final.reason = cite.reason
            final.confidence = min(final.confidence, 0.5)
        self.audit.record(
            "spend-policy",
            "decide",
            request_id=state["request_id"],
            decision=final.decision,
            cited=final.cited_clause,
            human_gate=final.human_gate_required,
        )
        return {"decision": final.model_dump()}

    async def escalate_node(self, state: SpendState) -> dict[str, Any]:
        """Create a GitHub review issue with a structured handoff payload."""
        request = state["request"]
        decision = state["decision"]
        body = (
            f"## Spend review handoff\n\n"
            f"- request_id: `{state['request_id']}`\n"
            f"- amount: ${decision.get('amount')}\n"
            f"- category: {request.get('category')}\n"
            f"- cited_clause: {decision.get('cited_clause')}\n"
            f"- confidence: {decision.get('confidence')}\n"
            f"- human_gate_required: {decision.get('human_gate_required')}\n"
            f"- reason: {decision.get('reason')}\n"
        )
        url = self.tools.create_issue(
            title=f"Spend review {state['request_id']} ${decision.get('amount')} {request.get('category')}",
            body=body,
            request_id=state["request_id"],
        )
        updated = dict(decision)
        updated["github_issue_url"] = url
        self.audit.record("spend-policy", "github_issue", request_id=state["request_id"], url=url)
        return {"github_issue_url": url, "decision": updated}

    async def write_audit_node(self, state: SpendState) -> dict[str, Any]:
        """Write decision_log through the Postgres MCP equivalent."""
        decision = dict(state["decision"])
        log_id = self.tools.write_audit(state["request_id"], decision)
        self.audit.record("spend-policy", "audit_log", request_id=state["request_id"], log_id=log_id)
        return {"audit_id": log_id}

    async def run(self, request_id: str, thread_id: str | None = None) -> dict[str, Any]:
        """Execute the full graph for one expense request."""
        config = {"configurable": {"thread_id": thread_id or request_id}}
        return await self._graph.ainvoke({"request_id": request_id}, config=config)

    async def resume(self, thread_id: str) -> dict[str, Any]:
        """Resume a checkpointed thread from the last completed node."""
        config = {"configurable": {"thread_id": thread_id}}
        return await self._graph.ainvoke(None, config=config)


def _chunks_match_category(chunks: list[dict[str, Any]], category: str) -> bool:
    """True when retrieved clause families look relevant to the request category."""
    cat = (category or "").lower()
    ids = " ".join(str(c.get("clause_id", "")) for c in chunks).upper()
    mapping = {
        "meal": "MEAL",
        "lunch": "MEAL",
        "software": "SOFT",
        "saas": "SOFT",
        "hotel": "TRV",
        "airfare": "TRV",
        "rideshare": "TRV",
        "laptop": "EQP",
        "peripheral": "EQP",
        "client_entertainment": "MEAL",
    }
    token = mapping.get(cat)
    return (token in ids) if token else bool(chunks)
