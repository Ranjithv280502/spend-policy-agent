"""HTTP client for mcp-gateway — search tools and invoke with RBAC headers."""

from skills.gateway_proxy.client import GatewayClient, GatewayToolResult
from skills.gateway_proxy.mock import MockGatewayClient

__all__ = ["GatewayClient", "GatewayToolResult", "MockGatewayClient"]
