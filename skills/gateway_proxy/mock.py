"""Deterministic gateway stub for CI and unit tests."""

from typing import Any

from skills.gateway_proxy.client import GatewayToolResult


class MockGatewayClient:
    """Record tool calls and return fixtures without a live gateway."""

    def __init__(self, email: str = "agent@example.com", fixtures: dict[str, Any] | None = None):
        self.email = email
        self.fixtures = fixtures or {}
        self.calls: list[dict[str, Any]] = []

    async def search_tools(self, query: str, top_k: int = 8) -> list[dict[str, Any]]:
        """Return fixture tools ranked by naive token overlap."""
        tools = self.fixtures.get("tools", [])
        ranked = sorted(
            tools,
            key=lambda t: sum(1 for w in query.lower().split() if w in t.get("description", "").lower()),
            reverse=True,
        )
        return ranked[:top_k]

    async def call_tool(self, tool_name: str, arguments: dict[str, Any] | None = None) -> GatewayToolResult:
        """Append to the call log and return a fixture string."""
        arguments = arguments or {}
        self.calls.append({"tool": tool_name, "arguments": arguments, "caller": self.email})
        responses = self.fixtures.get("responses", {})
        output = responses.get(tool_name) or f"mock ok: {tool_name}"
        if callable(output):
            output = output(arguments)
        return GatewayToolResult(success=True, tool_name=tool_name, output=str(output), decision="allowed")

    async def health(self) -> dict[str, Any]:
        """Report mock health."""
        return {"status": "ok", "mock": True}
