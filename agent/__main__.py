"""CLI: python -m agent EXP-0001 [--live|--mock]"""

import argparse
import asyncio
import json
import os
import sys

from dotenv import load_dotenv

load_dotenv()


async def _main() -> None:
    """Run one expense request through the LangGraph agent."""
    parser = argparse.ArgumentParser(description="Spend policy agent")
    parser.add_argument("request_id", nargs="?", default="EXP-0001")
    parser.add_argument("--mock", action="store_true", help="Force deterministic policy engine")
    parser.add_argument("--live", action="store_true", help="Force Nvidia NIM reasoning")
    args = parser.parse_args()
    if args.live and args.mock:
        parser.error("use either --live or --mock")
    if args.mock:
        os.environ["MOCK_LLM"] = "1"
    if args.live:
        os.environ["MOCK_LLM"] = "0"

    from agent.settings import get_settings
    from skills.llm_adapter import nvidia_configured

    settings = get_settings()
    if settings.nvidia_api_key:
        os.environ["NVIDIA_API_KEY"] = settings.nvidia_api_key
        os.environ["NVIDIA_BASE_URL"] = settings.nvidia_base_url
        os.environ["NVIDIA_MODEL"] = settings.nvidia_model
    live = nvidia_configured()
    print(
        f"[agent] backend={'nvidia ' + settings.nvidia_model if live else 'mock'} request={args.request_id}",
        file=sys.stderr,
    )
    if args.live and not live:
        raise SystemExit("Live mode requested but NVIDIA_API_KEY is missing")

    from agent.graph import SpendPolicyAgent

    agent = SpendPolicyAgent()
    result = await agent.run(args.request_id)
    out = {
        "backend": "nvidia" if live else "mock",
        "decision": result.get("decision"),
        "react_steps": result.get("react_steps"),
        "retrieved_clauses": [c.get("clause_id") for c in (result.get("retrieved") or [])],
        "github_issue_url": result.get("github_issue_url"),
        "audit_id": result.get("audit_id"),
    }
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    asyncio.run(_main())
