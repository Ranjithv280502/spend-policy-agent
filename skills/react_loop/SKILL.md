# ReAct Loop

Thought → Action (one MCP tool) → Observation, with a hard `max_react_steps` cap.

Used by spend-policy-agent to retrieve handbook chunks, observe clause IDs, and re-query before deciding. Hitting the step limit escalates (abstain) instead of guessing.
