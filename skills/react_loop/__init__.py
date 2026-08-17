"""Thought → Action → Observation loop with a capped step budget."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

ToolFn = Callable[..., Awaitable[str] | str]


@dataclass
class ReActStep:
    """One Thought/Action/Observation turn."""

    thought: str
    action: str
    action_input: dict[str, Any]
    observation: str


@dataclass
class ReActResult:
    """Final scratchpad after the loop stops or hits max steps."""

    steps: list[ReActStep] = field(default_factory=list)
    finished: bool = False
    finish_payload: dict[str, Any] = field(default_factory=dict)
    hit_limit: bool = False


class ReActLoop:
    """Iterative retrieve-or-proceed loop used before a spend decision."""

    def __init__(self, max_steps: int = 4):
        self.max_steps = max_steps

    async def run(
        self,
        think: Callable[[list[ReActStep]], Awaitable[tuple[str, str, dict[str, Any]]]],
        tools: dict[str, ToolFn],
    ) -> ReActResult:
        """Call think() then the named tool until finish or max_react_steps."""
        result = ReActResult()
        for _ in range(self.max_steps):
            thought, action, action_input = await think(result.steps)
            action_l = (action or "").lower()
            if action_l in {"finish", "proceed", "decide"}:
                result.finished = True
                result.finish_payload = action_input
                result.steps.append(ReActStep(thought, "finish", action_input, "proceed"))
                return result
            tool = tools.get(action) or tools.get(action_l)
            if not tool:
                obs = f"unknown tool {action}"
            else:
                maybe = tool(**action_input) if action_input else tool()
                obs = await maybe if hasattr(maybe, "__await__") else str(maybe)
            result.steps.append(ReActStep(thought, action, action_input, str(obs)))
        result.hit_limit = True
        return result
