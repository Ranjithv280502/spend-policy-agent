"""Pydantic parse-with-retry helpers for agent JSON."""

from typing import Generic, TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class StructuredParseError(ValueError):
    """Raised when model output cannot be coerced into the target schema."""


def parse_with_retry(model: type[T], text: str, max_attempts: int = 2) -> T:
    """Parse JSON-ish model output and strip markdown fences if present."""
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        cleaned = "\n".join(lines[1:-1] if lines and lines[-1].startswith("```") else lines[1:])
    last_error: Exception | None = None
    for _ in range(max_attempts):
        try:
            return model.model_validate_json(cleaned)
        except ValidationError as exc:
            last_error = exc
            cleaned = cleaned.replace("'", '"')
    raise StructuredParseError(str(last_error) if last_error else "parse failed")
