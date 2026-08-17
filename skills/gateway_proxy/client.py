"""Typed result and live HTTP client for mcp-gateway."""

from dataclasses import dataclass, field
from typing import Any

import httpx


@dataclass
class GatewayToolResult:
    """Normalized tool-call result from the gateway or a mock."""

    success: bool
    tool_name: str
    output: str = ""
    decision: str = "allowed"
    latency_ms: float = 0.0
    error: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


class GatewayClient:
    """Authenticate and call tools through mcp-gateway."""

    def __init__(self, base_url: str, email: str, password: str, timeout: float = 60.0):
        self.base_url = base_url.rstrip("/")
        self.email = email
        self.password = password
        self.timeout = timeout
        self._token: str | None = None

    async def _ensure_token(self, client: httpx.AsyncClient) -> str:
        """Fetch a JWT if this client does not already have one."""
        if self._token:
            return self._token
        resp = await client.post(
            f"{self.base_url}/auth/token",
            data={"username": self.email, "password": self.password},
        )
        resp.raise_for_status()
        self._token = resp.json()["access_token"]
        return self._token

    async def _auth_headers(self, client: httpx.AsyncClient) -> dict[str, str]:
        """Return Authorization headers for a gateway request."""
        token = await self._ensure_token(client)
        return {"Authorization": f"Bearer {token}"}

    async def search_tools(self, query: str, top_k: int = 8) -> list[dict[str, Any]]:
        """Semantically search gateway-registered tools."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            headers = await self._auth_headers(client)
            resp = await client.post(
                f"{self.base_url}/tools/search",
                json={"query": query, "top_k": top_k},
                headers=headers,
            )
            resp.raise_for_status()
            return resp.json().get("results", [])

    async def call_tool(self, tool_name: str, arguments: dict[str, Any] | None = None) -> GatewayToolResult:
        """Invoke a namespaced tool via the gateway."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            headers = await self._auth_headers(client)
            resp = await client.post(
                f"{self.base_url}/tools/call",
                json={"tool_name": tool_name, "arguments": arguments or {}},
                headers=headers,
            )
            data = resp.json() if resp.content else {}
            if resp.status_code >= 400:
                detail = data.get("detail", data)
                if isinstance(detail, dict):
                    return GatewayToolResult(
                        success=False,
                        tool_name=tool_name,
                        decision=detail.get("decision", "denied"),
                        error=str(detail.get("reason") or detail),
                        raw=detail,
                    )
                return GatewayToolResult(
                    success=False,
                    tool_name=tool_name,
                    decision="error",
                    error=str(detail),
                    raw={"status_code": resp.status_code},
                )
            return GatewayToolResult(
                success=bool(data.get("success", True)),
                tool_name=tool_name,
                output=str(data.get("result", data.get("output", ""))),
                decision=data.get("decision", "allowed"),
                latency_ms=float(data.get("latency_ms", 0)),
                raw=data,
            )

    async def health(self) -> dict[str, Any]:
        """GET /health on the gateway."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.get(f"{self.base_url}/health")
            resp.raise_for_status()
            return resp.json()
