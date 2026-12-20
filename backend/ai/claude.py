"""Anthropic Claude provider."""

from __future__ import annotations

import httpx

BASE = "https://api.anthropic.com"
API_VERSION = "2023-06-01"


def _error_text(response: httpx.Response) -> str:
    try:
        payload = response.json()
    except Exception:
        return f"HTTP {response.status_code}: {response.text[:300]}"
    error = payload.get("error") if isinstance(payload, dict) else None
    if isinstance(error, dict):
        return f"HTTP {response.status_code}: {error.get('message') or error}"
    return f"HTTP {response.status_code}: {str(payload)[:300]}"


def list_models(api_key: str, base_url: str = BASE) -> list[str]:
    url = f"{(base_url or BASE).rstrip('/')}/v1/models"
    headers = {"x-api-key": api_key, "anthropic-version": API_VERSION}
    with httpx.Client(timeout=20) as client:
        response = client.get(url, headers=headers, params={"limit": 100})
    if response.status_code != 200:
        raise RuntimeError(_error_text(response))
    data = response.json()
    return sorted({item.get("id", "") for item in data.get("data", []) if item.get("id")})


def generate_json(
    api_key: str,
    model: str,
    system: str,
    user: str,
    schema: dict,
    base_url: str = BASE,
    timeout: float = 90.0,
) -> dict:
    """Force a single tool call so the answer is always structured JSON."""
    url = f"{(base_url or BASE).rstrip('/')}/v1/messages"
    body = {
        "model": model,
        "max_tokens": 2000,
        "temperature": 0.2,
        "system": system,
        "messages": [{"role": "user", "content": user}],
        "tools": [
            {
                "name": "emit_plan",
                "description": "Return the editing plan for the project.",
                "input_schema": schema,
            }
        ],
        "tool_choice": {"type": "tool", "name": "emit_plan"},
    }
    headers = {"x-api-key": api_key, "anthropic-version": API_VERSION}
    with httpx.Client(timeout=timeout) as client:
        response = client.post(url, json=body, headers=headers)
    if response.status_code != 200:
        raise RuntimeError(_error_text(response))
    data = response.json()
    for block in data.get("content") or []:
        if block.get("type") == "tool_use" and isinstance(block.get("input"), dict):
            return block["input"]
    raise RuntimeError("The model did not return a plan.")


def test_connection(api_key: str, model: str, base_url: str = BASE) -> tuple[bool, str]:
    try:
        models = list_models(api_key, base_url)
    except Exception as exc:
        return False, f"Connection failed: {exc}"
    if model and models and model not in models:
        return False, f"Key works, but the model '{model}' is not in this account's model list."
    return True, f"Connected to Claude. {len(models)} models available."
