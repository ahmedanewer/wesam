"""Google Gemini provider: model listing and a real connection test."""

from __future__ import annotations

import httpx

BASE = "https://generativelanguage.googleapis.com/v1beta"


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
    url = f"{(base_url or BASE).rstrip('/')}/models"
    with httpx.Client(timeout=20) as client:
        response = client.get(url, params={"key": api_key, "pageSize": 200})
    if response.status_code != 200:
        raise RuntimeError(_error_text(response))
    data = response.json()
    names = []
    for item in data.get("models", []):
        name = item.get("name", "")
        methods = item.get("supportedGenerationMethods") or []
        if "generateContent" in methods or not methods:
            names.append(name.split("/")[-1])
    return sorted(set(names))


def _upper_schema(node):
    """Gemini wants upper-case type names."""
    if isinstance(node, dict):
        out = {}
        for key, value in node.items():
            if key == "type" and isinstance(value, str):
                out[key] = value.upper()
            else:
                out[key] = _upper_schema(value)
        return out
    if isinstance(node, list):
        return [_upper_schema(item) for item in node]
    return node


def generate_json(
    api_key: str,
    model: str,
    system: str,
    user: str,
    schema: dict,
    base_url: str = BASE,
    timeout: float = 90.0,
) -> dict:
    """One JSON-only generation call. Raises RuntimeError with the provider's own message."""
    import json

    url = f"{(base_url or BASE).rstrip('/')}/models/{model}:generateContent"
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
            "responseSchema": _upper_schema(schema),
        },
    }
    with httpx.Client(timeout=timeout) as client:
        response = client.post(url, json=body, headers={"x-goog-api-key": api_key})
    if response.status_code != 200:
        raise RuntimeError(_error_text(response))
    data = response.json()
    candidates = data.get("candidates") or []
    if not candidates:
        blocked = (data.get("promptFeedback") or {}).get("blockReason")
        raise RuntimeError(f"The model returned no answer{f' (blocked: {blocked})' if blocked else ''}.")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    text = "".join(part.get("text", "") for part in parts).strip()
    if not text:
        raise RuntimeError("The model returned an empty answer.")
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"The model did not return valid JSON: {exc}") from exc


def test_connection(api_key: str, model: str, base_url: str = BASE) -> tuple[bool, str]:
    try:
        models = list_models(api_key, base_url)
    except Exception as exc:
        return False, f"Connection failed: {exc}"
    if model and model not in models:
        return False, f"Key works, but the model '{model}' is not available to it. {len(models)} models are visible."
    return True, f"Connected to Gemini. {len(models)} models available."
