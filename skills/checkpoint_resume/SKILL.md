# Checkpoint Resume

Kill the graph mid-run and resume from the last completed node using a LangGraph checkpointer (`MemorySaver` in mock/CI, Postgres when `POSTGRES_DSN` is set).

```powershell
python scripts/demo_kill_resume.py
```
