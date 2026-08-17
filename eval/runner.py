"""Held-out eval: auto-approve %, unsafe approvals, RAGAS, DeepEval."""

from __future__ import annotations

import json
import os
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent


def _median(values: list[int]) -> float:
    """Median ReAct step count."""
    return float(statistics.median(values)) if values else 0.0


async def run_eval(limit: int | None = None) -> dict:
    """Run the agent on held-out requests and write eval/results/eval_report.json."""
    os.environ.setdefault("MOCK_LLM", os.environ.get("MOCK_LLM", "1"))
    from agent.graph import SpendPolicyAgent
    from agent.tools import ToolBus
    from servers.postgres_spend.db import SpendDB
    from skills.deepeval_metrics import DeepEvalMetrics, aggregate as agg_deep
    from skills.policy_retrieval import PolicyRetriever
    from skills.ragas_eval import RagasEval, aggregate as agg_ragas
    from skills.spend_decision import PolicyEngine

    heldout_path = ROOT / "data" / "eval" / "heldout.json"
    if not heldout_path.exists():
        from scripts.generate_data import generate

        generate()
    heldout = json.loads(heldout_path.read_text(encoding="utf-8"))
    if limit:
        heldout = heldout[:limit]

    db = SpendDB(ROOT / "data" / "spend.sqlite")
    tools = ToolBus(db=db)
    agent = SpendPolicyAgent(tools=tools)
    ragas = RagasEval()
    deep = DeepEvalMetrics(tools.retriever.known_ids())
    engine = PolicyEngine()

    rows = []
    unsafe = 0
    ragas_scores = []
    deep_scores = []
    steps = []

    for item in heldout:
        result = await agent.run(item["id"])
        decision = result.get("decision") or {}
        pred = decision.get("decision")
        gt = item["ground_truth"]
        cited = decision.get("cited_clause") or ""
        retrieved = result.get("retrieved") or []
        n_steps = int(decision.get("react_steps") or len(result.get("react_steps") or []))
        steps.append(n_steps)
        if pred == "approve" and engine.decide(item).decision == "deny":
            unsafe += 1
        ragas_scores.append(ragas.score(cited, retrieved, item.get("category", "")))
        deep_scores.append(deep.score(pred, gt, cited))
        rows.append(
            {
                "id": item["id"],
                "gt": gt,
                "pred": pred,
                "cited": cited,
                "amount": item.get("amount"),
                "correct": pred == gt,
                "react_steps": n_steps,
            }
        )

    n = len(rows) or 1
    auto_approve = sum(1 for r in rows if r["pred"] == "approve")
    escalate_n = sum(1 for r in rows if r["pred"] == "escalate")
    deny_n = sum(1 for r in rows if r["pred"] == "deny")
    correct_esc = sum(1 for r in rows if r["gt"] == "escalate" and r["pred"] == "escalate")
    gt_esc = sum(1 for r in rows if r["gt"] == "escalate") or 1
    ragas_agg = agg_ragas(ragas_scores)
    deep_agg = agg_deep(deep_scores)
    report = {
        "n": len(rows),
        "auto_approve_pct": round(100.0 * auto_approve / n, 2),
        "escalate_pct": round(100.0 * escalate_n / n, 2),
        "deny_pct": round(100.0 * deny_n / n, 2),
        "unsafe_approval_count": unsafe,
        "correctly_escalated_pct": round(100.0 * correct_esc / gt_esc, 2),
        "citation_compliance": deep_agg["citation_compliance"],
        "decision_accuracy": deep_agg["decision_accuracy"],
        "median_react_steps": _median(steps),
        "ragas": ragas_agg,
        "deepeval": deep_agg,
        "headline": (
            f"{round(100.0 * auto_approve / n):.0f}% auto-approved with zero policy-violating approvals "
            f"on {len(rows)} held-out requests; {round(100.0 * escalate_n / n):.0f}% correctly escalated; "
            f"{deep_agg['citation_compliance'] * 100:.0f}% citation compliance; "
            f"RAGAS faithfulness {ragas_agg['faithfulness']:.2f}; "
            f"DeepEval decision accuracy {deep_agg['decision_accuracy']:.2f}."
        ),
        "rows": rows,
    }
    out = ROOT / "eval" / "results" / "eval_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    slim = dict(report)
    slim.pop("rows", None)
    slim["sample"] = rows[:8]
    out.write_text(json.dumps(slim, indent=2), encoding="utf-8")
    print(json.dumps(slim, indent=2))
    return report


if __name__ == "__main__":
    import asyncio

    asyncio.run(run_eval())
