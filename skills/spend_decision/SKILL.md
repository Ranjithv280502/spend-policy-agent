# Spend Decision Skill

Structured output for the spend-policy agent.

```python
from skills.spend_decision import SpendDecision, PolicyEngine
```

Schema: `{decision, cited_clause, confidence, amount, human_gate_required}`.

`PolicyEngine` is the deterministic rule layer used for ground truth and mock LLM. Live Nvidia reasoning still cannot bypass hard gates (citation, 0.75 confidence, $500 human gate).
