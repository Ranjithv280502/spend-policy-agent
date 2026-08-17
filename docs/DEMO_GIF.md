# How to record the README demo GIF (~60s)

1. Generate data once: `python scripts/generate_data.py`
2. Start ScreenToGif / OBS.
3. Run:

```powershell
.\scripts\demo_flow.ps1
```

4. Save as `docs/demo.gif`.

**What to show:** `$47` lunch auto-approve with `POL-MEAL-01` → kill before `decide` → resume from checkpoint → `decision_log` row.
