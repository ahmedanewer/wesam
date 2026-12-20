"""OpenAI (and any OpenAI-compatible endpoint)."""

from __future__ import annotations

import httpx

BASE = "https://api.openai.com/v1"


def _error_text(response: httpx.Response) -> str:
    try:
        payload = response.json()
    except Exception:
        return f"HTTP {response.status_code}: {response.text[:300]}"
    error = payload.get("error") if isinstance(payload, dict) else None
    if isinstance(error, dict):
        return f"HTTP {response.status_code}: {error.get('message') or error}"
    return f"HTTP {response.status_code}: {str(payload)[:300]}"


def _headers(api_key: str, extra: dict[str, str] | None = None) -> dict[str, str]:
    headers = {"Authorization": f"Bearer {api_key}"}
    if extra:
        headers.update({str(k): str(v) for k, v in extra.items()})
    return headers


def list_models(api_key: str, base_url: str = BASE, extra: dict[str, str] | None = None) -> list[str]:
    url = f"{(base_url or BASE).rstrip('/')}/models"
    with httpx.Client(timeout=20) as client:
        response = client.get(url, headers=_headers(api_key, extra))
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
    extra: dict[str, str] | None = None,
) -> dict:
    """Chat completion constrained to a JSON object."""
    import json

    url = f"{(base_url or BASE).rstrip('/')}/chat/completions"
    body = {
        "model": model,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    with httpx.Client(timeout=timeout) as client:
        response = client.post(url, json=body, headers=_headers(api_key, extra))
    if response.status_code != 200:
        raise RuntimeError(_error_text(response))
    data = response.json()
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError("The model returned no answer.")
    text = ((choices[0].get("message") or {}).get("content") or "").strip()
    if not text:
        raise RuntimeError("The model returned an empty answer.")
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"The model did not return valid JSON: {exc}") from exc


def test_connection(
    api_key: str, model: str, base_url: str = BASE, extra: dict[str, str] | None = None
) -> tuple[bool, str]:
    try:
        models = list_models(api_key, base_url, extra)
    except Exception as exc:
        return False, f"Connection failed: {exc}"
    if model and model not in models:
        return False, f"Key works, but the model '{model}' is not in this account's model list."
    return True, f"Connected. {len(models)} models available."
