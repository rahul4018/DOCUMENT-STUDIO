from __future__ import annotations

from typing import Any

import httpx
from django.conf import settings


class AiUnavailable(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


def ollama_base_url() -> str:
    return getattr(settings, "OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")


def ollama_model() -> str:
    return getattr(settings, "OLLAMA_MODEL", "llama3.2")


def ai_status() -> dict[str, Any]:
    enabled = bool(getattr(settings, "ENABLE_LOCAL_AI", False))
    base = ollama_base_url()
    if not enabled:
        return {
            "enabled": False,
            "available": False,
            "base_url": base,
            "model": ollama_model(),
            "message": "Local AI is disabled. Set ENABLE_LOCAL_AI=true and run Ollama.",
        }
    try:
        with httpx.Client(timeout=3.0) as client:
            res = client.get(f"{base}/api/tags")
            res.raise_for_status()
            models = [m.get("name") for m in res.json().get("models", []) if isinstance(m, dict)]
            return {
                "enabled": True,
                "available": True,
                "base_url": base,
                "model": ollama_model(),
                "models": models,
                "message": "Ollama reachable.",
            }
    except Exception as exc:  # noqa: BLE001
        return {
            "enabled": True,
            "available": False,
            "base_url": base,
            "model": ollama_model(),
            "message": f"Ollama not reachable: {exc}",
        }


def chat_completion(*, prompt: str, system: str | None = None) -> str:
    if not getattr(settings, "ENABLE_LOCAL_AI", False):
        raise AiUnavailable("AI_DISABLED", "Local AI is disabled (ENABLE_LOCAL_AI=false).")
    prompt = (prompt or "").strip()
    if not prompt:
        raise AiUnavailable("EMPTY_PROMPT", "Prompt is required.")
    if len(prompt) > 12000:
        raise AiUnavailable("PROMPT_TOO_LONG", "Prompt exceeds 12k characters.")

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": ollama_model(),
        "messages": messages,
        "stream": False,
    }
    try:
        with httpx.Client(timeout=120.0) as client:
            res = client.post(f"{ollama_base_url()}/api/chat", json=payload)
            if res.status_code >= 400:
                raise AiUnavailable("OLLAMA_ERROR", res.text[:400] or f"HTTP {res.status_code}")
            data = res.json()
            content = (data.get("message") or {}).get("content") or data.get("response") or ""
            content = str(content).strip()
            if not content:
                raise AiUnavailable("EMPTY_RESPONSE", "Ollama returned an empty response.")
            return content
    except AiUnavailable:
        raise
    except Exception as exc:  # noqa: BLE001
        raise AiUnavailable("OLLAMA_UNREACHABLE", f"Could not reach Ollama: {exc}") from exc
