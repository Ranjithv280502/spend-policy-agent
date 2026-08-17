"""LangGraph checkpointer factory and kill/resume helpers."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from langgraph.checkpoint.memory import MemorySaver


class CheckpointResume:
    """In-memory checkpointer with optional Postgres saver when a DSN is set."""

    def __init__(self, postgres_dsn: str = ""):
        self.postgres_dsn = postgres_dsn
        self._memory = MemorySaver()

    def memory(self) -> MemorySaver:
        """Return the process-local MemorySaver used by tests and mock demos."""
        return self._memory


@asynccontextmanager
async def checkpoint_saver(postgres_dsn: str = "") -> AsyncIterator[Any]:
    """Yield a Postgres AsyncPostgresSaver when configured, else MemorySaver."""
    if postgres_dsn:
        try:
            from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

            async with AsyncPostgresSaver.from_conn_string(postgres_dsn) as saver:
                await saver.setup()
                yield saver
                return
        except Exception:
            pass
    yield MemorySaver()
