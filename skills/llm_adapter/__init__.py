"""Nvidia NIM chat completions for reasoning; mock mode for CI."""

from __future__ import annotations

import asyncio
import json
import os
import re
import sys


def _sync_nvidia_env() -> None:
    """Copy .env Settings into os.environ so live NIM calls see the key."""
    try:
        from agent.settings import get_settings

        settings = get_settings()
        if settings.nvidia_api_key:
            os.environ.setdefault("NVIDIA_API_KEY", settings.nvidia_api_key)
        if settings.nvidia_base_url:
            os.environ.setdefault("NVIDIA_BASE_URL", settings.nvidia_base_url)
        if settings.nvidia_model:
            os.environ.setdefault("NVIDIA_MODEL", settings.nvidia_model)
        if settings.mock_llm:
            os.environ.setdefault("MOCK_LLM", "1")
    except Exception:
        pass


def nvidia_configured() -> bool:
    """True when an API key is present and MOCK_LLM is not forced."""
    _sync_nvidia_env()
    if os.environ.get("MOCK_LLM") == "1":
        return False
    return bool(os.environ.get("NVIDIA_API_KEY"))


async def llm_complete(system: str, user: str, json_mode: bool = False) -> str:
    """Complete a chat prompt via Nvidia Llama 3.3, or a deterministic mock."""
    _sync_nvidia_env()
    live = nvidia_configured()
    if not live:
        print("[llm] mock (MOCK_LLM=1 or no NVIDIA_API_KEY)", file=sys.stderr)
        return _mock_response(system, user, json_mode)
    model = os.environ.get("NVIDIA_MODEL", "meta/llama-3.3-70b-instruct")
    print(f"[llm] LIVE nvidia {model}", file=sys.stderr)
    try:
        text = await _nvidia_chat(system, user, json_mode)
        print(f"[llm] LIVE ok ({len(text)} chars)", file=sys.stderr)
        return text
    except (asyncio.TimeoutError, TimeoutError) as exc:
        print(f"[llm] LIVE nvidia timeout; finishing this step. ({exc})", file=sys.stderr)
        if json_mode and "react" in system.lower():
            return json.dumps({"thought": "NIM timeout; proceed with retrieved chunks", "action": "finish", "action_input": {}})
        if json_mode:
            return json.dumps({"decision": "escalate", "cited_clause": "POL-ESC-03", "confidence": 0.5, "reason": "nvidia timeout — abstain"})
        return "NVIDIA timeout"
    except Exception as exc:
        print(f"[llm] LIVE nvidia failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise


async def _nvidia_chat(system: str, user: str, json_mode: bool) -> str:
    """Call Nvidia NIM OpenAI-compatible chat completions."""
    from openai import AsyncOpenAI

    client = AsyncOpenAI(
        base_url=os.environ.get("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1"),
        api_key=os.environ.get("NVIDIA_API_KEY", ""),
    )
    model = os.environ.get("NVIDIA_MODEL", "meta/llama-3.3-70b-instruct")
    sys_content = system + ("\n\nRespond with valid JSON only." if json_mode else "")
    completion = await asyncio.wait_for(
        client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": sys_content},
                {"role": "user", "content": user},
            ],
            temperature=0.1,
            top_p=0.7,
            max_tokens=512 if json_mode else 256,
            stream=False,
        ),
        timeout=240.0,
    )
    text = (completion.choices[0].message.content or "").strip()
    return _extract_json(text) if json_mode else text


def _extract_json(text: str) -> str:
    """Strip fences and return the outermost JSON object."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start != -1 and end > start:
        return cleaned[start : end + 1]
    return cleaned


def _mock_response(system: str, user: str, json_mode: bool) -> str:
    """Deterministic JSON used when Nvidia is unavailable."""
    if json_mode and "react" in system.lower():
        if "observation" in user.lower() or "chunks" in user.lower():
            return json.dumps({"thought": "Matching clause found", "action": "finish", "action_input": {}})
        return json.dumps(
            {
                "thought": "Need policy chunks for this expense",
                "action": "retrieve",
                "action_input": {"query": user[:200]},
            }
        )
    if json_mode:
        return json.dumps(
            {
                "decision": "escalate",
                "cited_clause": "POL-ESC-03",
                "confidence": 0.6,
                "reason": "mock abstain",
            }
        )
    return "Retrieved policy chunks; proceed to decide."
