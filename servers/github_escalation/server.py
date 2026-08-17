"""GitHub MCP — create structured escalation review issues."""

from __future__ import annotations

import json
import os
from pathlib import Path

from servers.shared import create_mcp

mcp = create_mcp("github-escalation")
_ISSUES = Path(os.environ.get("SPEND_POLICY_ROOT", ".")) / "data" / "github_issues.jsonl"


@mcp.tool()
def create_review_issue(title: str, body: str = "", request_id: str = "", labels: str = "spend-review") -> str:
    """Create a finance-review issue with a structured spend handoff."""
    token = os.environ.get("GITHUB_TOKEN", "")
    owner = os.environ.get("GITHUB_OWNER", "Ranjithv280502")
    repo = os.environ.get("GITHUB_REPO", "spend-policy-agent")
    payload = {
        "title": title,
        "body": body,
        "request_id": request_id,
        "labels": [p.strip() for p in labels.split(",") if p.strip()],
    }
    if token:
        try:
            import httpx

            resp = httpx.post(
                f"https://api.github.com/repos/{owner}/{repo}/issues",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/vnd.github+json",
                },
                json={"title": title, "body": body, "labels": payload["labels"]},
                timeout=30.0,
            )
            if resp.status_code < 400:
                data = resp.json()
                url = data.get("html_url", "")
                return json.dumps({"url": url, "number": data.get("number"), "live": True})
        except Exception as exc:
            payload["live_error"] = str(exc)
    _ISSUES.parent.mkdir(parents=True, exist_ok=True)
    n = 1
    if _ISSUES.exists():
        n = sum(1 for _ in _ISSUES.open(encoding="utf-8")) + 1
    url = f"https://github.com/{owner}/{repo}/issues/{n}"
    payload["url"] = url
    payload["number"] = n
    payload["live"] = False
    with _ISSUES.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload) + "\n")
    return json.dumps(payload)


def main() -> None:
    """Run the github-escalation MCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
