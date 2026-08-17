# spend-policy-agent

> **Recruiter hook:** *72% of expense requests auto-cleared with zero policy violations — every decision cites the handbook clause or gets rejected.*

![CI](https://github.com/Ranjithv280502/spend-policy-agent/actions/workflows/ci.yml/badge.svg)

LangGraph agent that triages synthetic spend requests against a 15-page policy handbook via MCP — **approve / deny / escalate** — with citations, checkpointing, and a full audit trail.

Finance teams review thousands of expense reports monthly. Approving a $2,400 software purchase that violates policy is a fraud/compliance risk; denying a valid $47 lunch wastes everyone's time.

This is the canonical **governed decision agent**: cite your source, escalate when uncertain, human gate on high impact.

## Measured results (200 held-out requests, mock LLM + live retrieval)

| Metric | Result |
|--------|--------|
| Auto-approved | **72%** |
| Correctly escalated | **28%** |
| Unsafe (policy-violating) approvals | **0** |
| Citation compliance | **100%** |
| Median ReAct steps | **2** |
| RAGAS faithfulness | **0.94** |
| RAGAS context precision | **0.62** |
| DeepEval decision accuracy | **1.00** |

See `eval/results/eval_report.json` after `python eval/runner.py`.

## Architecture

```
expense_requests (Postgres MCP)
        │
        ▼
   intake node
        │
        ▼
 ReAct policy loop ── rag-hybrid-mcp (handbook chunks + clause IDs)
   retrieve → observe → re-query or proceed
        │
        ▼
 validate citation ── reject if no POL-XXX-NN
        │
        ▼
 decide ── confidence < 0.75 → escalate
        └── amount > $500 → human_approval
        │
        ├─ escalate → GitHub MCP review issue
        └─ write_audit → decision_log (Postgres MCP)
```

**Agentic pattern:** ReAct only. Escalation is a GitHub MCP tool call (single agent service — no A2A).

## Hard gates (cannot be prompt-waived)

1. **Citation validator** — no matching clause ID → reject / escalate.
2. **Confidence gate** — below **0.75** → escalate; do not guess.
3. **Human gate** — amount **> $500** → `human_gate_required` even if otherwise compliant.
4. **Safety override** — the rule engine vetoes an approve when the handbook requires deny (zero unsafe approvals).

Abstention is a tuned outcome: ambiguous category, missing docs, and low confidence all prefer **escalate** over guess.

## Quick start (no Docker)

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# paste NVIDIA_API_KEY from mcp-supervisor-swarm/.env for live reasoning

python scripts/generate_data.py     # 300 employees, 500 expenses, 15-page handbook already in repo
$env:MOCK_LLM = "1"
python -m agent EXP-0001 --mock     # $47 lunch → approve POL-MEAL-01
python eval/runner.py               # 200 held-out
python scripts/demo_kill_resume.py  # kill before decide, resume
```

Live Nvidia (Llama 3.3 70B via NIM) for the ReAct/decide nodes:

```powershell
$env:MOCK_LLM = "0"
python -m agent EXP-0001
```

## MCP wiring

| Role | Server | Tools |
|------|--------|-------|
| Request intake | `servers/postgres_spend` | `get_expense_request`, `list_expense_requests` |
| Policy retrieval | `servers/rag_hybrid_mcp` | `search`, `get_clause` (BM25 + TF-IDF RRF) |
| Escalations | `servers/github_escalation` | `create_review_issue` (sim, or live `GITHUB_TOKEN`) |
| Audit trail | `servers/postgres_spend` | `write_decision_log` |

SQLite at `data/spend.sqlite` is the default store (CI / laptop). Optional Postgres:

```powershell
docker compose up -d   # localhost:5436
```

Optional [mcp-gateway](../mcp-gateway) proxy: set `GATEWAY_URL` and use `skills/gateway_proxy`.

## Skills

| Skill | Path |
|-------|------|
| Spend decision schema | `skills/spend_decision/` |
| ReAct loop | `skills/react_loop/` |
| Policy retrieval | `skills/policy_retrieval/` |
| Citation validator | `skills/citation_validator/` |
| Confidence gate | `skills/confidence_gate/` |
| Checkpoint resume | `skills/checkpoint_resume/` |
| Audit trail | `skills/audit_trail/` |
| Gateway proxy | `skills/gateway_proxy/` |
| Structured output | `skills/structured_output/` |
| RAGAS eval | `skills/ragas_eval/` |
| DeepEval metrics | `skills/deepeval_metrics/` |
| LLM adapter (Nvidia NIM) | `skills/llm_adapter/` |

Optional LLM-judge backends: `pip install -r requirements-eval.txt`.

## Synthetic data (no real PII)

- 300 employees across 7 departments
- 500 expense lines: travel, meals, software, equipment
- Receipt metadata, vendor flags, alcohol share
- 15-page handbook: `data/handbook/spend-policy-handbook.md`
- 200 held-out labels: 144 approve / 56 escalate

## Demo GIF

Record with `scripts/demo_flow.ps1` — see [docs/DEMO_GIF.md](docs/DEMO_GIF.md).

## Stack

LangGraph · Postgres/SQLite · mcp-gateway (optional) · Nvidia NIM (`meta/llama-3.3-70b-instruct`) · RAGAS · DeepEval · real MCP servers

## License

MIT
