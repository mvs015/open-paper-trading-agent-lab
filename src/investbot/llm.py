from __future__ import annotations

import json
from typing import Any

import requests

from .config import settings


class LLMConfigurationError(RuntimeError):
    pass


def deepseek_chat(
    messages: list[dict[str, str]],
    *,
    model: str | None = None,
    temperature: float = 0.2,
    max_tokens: int = 800,
    response_format: dict[str, str] | None = None,
) -> dict[str, Any]:
    if not settings.deepseek_api_key:
        raise LLMConfigurationError("DEEPSEEK_API_KEY is not configured.")
    payload: dict[str, Any] = {
        "model": model or settings.deepseek_model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if response_format:
        payload["response_format"] = response_format

    response = requests.post(
        f"{settings.deepseek_base_url.rstrip('/')}/chat/completions",
        headers={
            "Authorization": f"Bearer {settings.deepseek_api_key}",
            "Content-Type": "application/json",
        },
        data=json.dumps(payload),
        timeout=60,
    )
    response.raise_for_status()
    return response.json()


def deepseek_health_check() -> dict[str, Any]:
    result = deepseek_chat(
        [
            {
                "role": "system",
                "content": "You are a concise API health checker. Return JSON only.",
            },
            {
                "role": "user",
                "content": "Return {\"status\":\"ok\",\"purpose\":\"ai-invest-health-check\"}.",
            },
        ],
        max_tokens=80,
        response_format={"type": "json_object"},
    )
    content = result["choices"][0]["message"]["content"]
    return json.loads(content)

