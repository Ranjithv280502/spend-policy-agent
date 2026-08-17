"""Structured approve/deny/escalate verdict with citation."""

from typing import Literal

from pydantic import BaseModel, Field

DecisionType = Literal["approve", "deny", "escalate"]


class SpendDecision(BaseModel):
    """Pydantic output schema for a governed spend triage."""

    decision: DecisionType = Field(description="approve | deny | escalate")
    cited_clause: str = Field(description="Handbook clause ID such as POL-MEAL-01")
    confidence: float = Field(ge=0.0, le=1.0)
    amount: float = Field(ge=0.0)
    human_gate_required: bool = False
    reason: str = ""
    react_steps: int = 0
    github_issue_url: str | None = None
