"""MCP server factory compatible with FastMCP and MCPServer."""

try:
    from mcp.server.fastmcp import FastMCP as MCPServer
except ImportError:  # pragma: no cover
    from mcp.server.mcpserver import MCPServer  # type: ignore


def create_mcp(name: str) -> MCPServer:
    """Construct an MCP server instance by name."""
    return MCPServer(name)
