"""Stdio MCP client used to call postgres, rag-hybrid, and github servers."""

from __future__ import annotations

import os
import shutil
import sys
from contextlib import asynccontextmanager
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class MCPClient:
    """Connect to one MCP server over stdio and call tools."""

    def __init__(self, command: str, args: list[str], env: dict[str, str] | None = None):
        self.command = self._resolve(command)
        self.args = args
        self.env = env or {}

    @staticmethod
    def _resolve(command: str) -> str:
        """Prefer the current interpreter for python MCP servers."""
        if command in ("python", "python3"):
            return sys.executable
        found = shutil.which(command)
        return found or command

    @asynccontextmanager
    async def session(self):
        """Yield an initialized MCP ClientSession."""
        root = os.environ.get("SPEND_POLICY_ROOT", os.getcwd())
        env = os.environ.copy()
        env["PYTHONPATH"] = root + os.pathsep + env.get("PYTHONPATH", "")
        for key, value in self.env.items():
            if value:
                env[key] = value
        params = StdioServerParameters(command=self.command, args=self.args, env=env)
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                yield session

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> str:
        """Call a tool and join text content blocks."""
        async with self.session() as session:
            result = await session.call_tool(name, arguments)
            parts = []
            for content in result.content:
                parts.append(content.text if hasattr(content, "text") else str(content))
            return "\n".join(parts)


def local_server(module: str) -> MCPClient:
    """Factory for in-repo Python MCP servers."""
    return MCPClient("python", ["-m", module])
