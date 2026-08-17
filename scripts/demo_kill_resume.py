"""Kill mid-graph and resume from the last completed LangGraph node."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv
from langgraph.checkpoint.memory import MemorySaver

load_dotenv()
os.environ.setdefault("MOCK_LLM", "1")


async def main() -> None:
    """Interrupt before decide, then resume without re-running intake."""
    from agent.graph import SpendPolicyAgent
    from scripts.generate_data import generate

    if not os.path.exists("data/eval/heldout.json"):
        generate()

    saver = MemorySaver()
    agent = SpendPolicyAgent(checkpointer=saver, interrupt_before=["decide"])
    thread = "kill-resume-demo"
    partial = await agent.run("EXP-0001", thread_id=thread)
    print("=== killed before decide ===")
    print(json.dumps({"has_request": "request" in partial, "has_decision": "decision" in partial, "retrieved": len(partial.get("retrieved") or [])}, indent=2))

    final = await agent.resume(thread)
    print("=== resumed ===")
    print(json.dumps(final.get("decision"), indent=2, default=str))
    print("audit_id:", final.get("audit_id"))


if __name__ == "__main__":
    asyncio.run(main())
