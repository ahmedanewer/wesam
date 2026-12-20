"""Provider catalog and connection testing.

Keys never leave this module in full: callers pass a decrypted key in, and get
back a status message with the key redacted.
"""

from __future__ import annotations

from typing import Any

from ..security import redact
from . import claude, gemini, openai

PURPOSES = {
    "planning": "Editing instructions",
    "vision": "Video analysis",
}

CATALOG: dict[str, dict[str, Any]] = {
    "custom": {
        "label": "OpenAI-compatible endpoint (any provider)",
        "hint": "the key your provider gives you",
        "base_url": "",
        "docs": "",
        "suggested_models": [],
        "supports_headers": True,
    },
    "gemini": {
        "label": "Google Gemini (native)",
        "hint": "AIza... (Google AI Studio)",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "docs": "https://aistudio.google.com/apikey",
        "suggested_models": [
            "gemini-3.6-flash",
            "gemini-3.8-flash",
            "gemini-3.5-flash-lite",
            "gemini-4-neon",
        ],
    },
    "openai": {
        "label": "OpenAI",
        "hint": "sk-...",
        "base_url": "https://api.openai.com/v1",
        "docs": "https://platform.openai.com/api-keys",
        "suggested_models": [],
    },
    "anthropic": {
        "label": "Anthropic Claude",
        "hint": "sk-ant-...",
        "base_url": "https://api.anthropic.com",
        "docs": "https://console.anthropic.com/settings/keys",
        "suggested_models": [],
    },
}

# Prefills for the OpenAI-compatible adapter. They are only convenience values the
# user can edit; the adapter itself works with any endpoint that speaks the
# OpenAI chat-completions protocol, including a local server.
PRESETS: list[dict[str, Any]] = [
    {"id": "openrouter", "label": "OpenRouter", "base_url": "https://openrouter.ai/api/v1",
     "models": ["openai/gpt-4o-mini", "anthropic/claude-3.5-sonnet", "google/gemini-2.0-flash-001"]},
    {"id": "groq", "label": "Groq", "base_url": "https://api.groq.com/openai/v1",
     "models": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]},
    {"id": "deepseek", "label": "DeepSeek", "base_url": "https://api.deepseek.com/v1",
     "models": ["deepseek-chat", "deepseek-reasoner"]},
    {"id": "together", "label": "Together AI", "base_url": "https://api.together.xyz/v1",
     "models": ["meta-llama/Llama-3.3-70B-Instruct-Turbo"]},
    {"id": "fireworks", "label": "Fireworks AI", "base_url": "https://api.fireworks.ai/inference/v1",
     "models": ["accounts/fireworks/models/llama-v3p3-70b-instruct"]},
    {"id": "mistral", "label": "Mistral", "base_url": "https://api.mistral.ai/v1",
     "models": ["mistral-large-latest", "mistral-small-latest"]},
    {"id": "xai", "label": "xAI Grok", "base_url": "https://api.x.ai/v1", "models": ["grok-2-latest"]},
    {"id": "ollama", "label": "Ollama (local)", "base_url": "http://127.0.0.1:11434/v1",
     "models": ["llama3.1", "qwen2.5", "mistral"]},
    {"id": "lmstudio", "label": "LM Studio (local)", "base_url": "http://127.0.0.1:1234/v1",
     "models": ["local-model"]},
]


class ProviderError(ValueError):
    """Bad provider name or missing field."""


def catalog() -> list[dict[str, Any]]:
    return [{"id": key, **value} for key, value in CATALOG.items()]


def presets() -> list[dict[str, Any]]:
    return PRESETS


def validate(provider: str, purpose: str, api_key: str, base_url: str, model: str) -> None:
    if provider not in CATALOG:
        raise ProviderError(f"Unknown provider '{provider}'")
    if purpose not in PURPOSES:
        raise ProviderError(f"Unknown purpose '{purpose}'")
    if not api_key or len(api_key.strip()) < 8:
        raise ProviderError("The API key looks too short.")
    if provider == "custom" and not base_url.strip():
        raise ProviderError(
            "An OpenAI-compatible provider needs a base URL, for example https://openrouter.ai/api/v1 "
            "or http://127.0.0.1:11434/v1 for a local server."
        )
    if not model.strip():
        raise ProviderError("Enter the model name your provider expects (it is free text).")


def test_connection(
    provider: str,
    api_key: str,
    model: str,
    base_url: str = "",
    extra: dict[str, str] | None = None,
) -> tuple[bool, str]:
    """Make a real network call. Errors come back verbatim, with the key removed."""
    try:
        if provider == "gemini":
            ok, message = gemini.test_connection(api_key, model, base_url or CATALOG["gemini"]["base_url"])
        elif provider in {"openai", "custom"}:
            ok, message = openai.test_connection(api_key, model, base_url or CATALOG["openai"]["base_url"], extra)
        elif provider == "anthropic":
            ok, message = claude.test_connection(api_key, model, base_url or CATALOG["anthropic"]["base_url"])
        else:
            raise ProviderError(f"Unknown provider '{provider}'")
    except ProviderError:
        raise
    except Exception as exc:  # network, DNS, TLS
        return False, f"Connection failed: {exc}"
    return ok, redact(message, api_key)


class GenerationError(RuntimeError):
    """The provider refused or failed the generation. Message is shown to the user."""


def generate_json(
    provider: str,
    api_key: str,
    model: str,
    system: str,
    user: str,
    schema: dict,
    base_url: str = "",
    extra: dict[str, str] | None = None,
) -> dict:
    """Ask the configured provider for one JSON object, with its real errors passed up."""
    if provider not in CATALOG:
        raise GenerationError(f"Unknown provider '{provider}'")
    if not model:
        raise GenerationError("No model is set for this provider. Choose one in Settings.")
    try:
        if provider == "gemini":
            return gemini.generate_json(api_key, model, system, user, schema, base_url or CATALOG["gemini"]["base_url"])
        if provider in {"openai", "custom"}:
            return openai.generate_json(
                api_key, model, system, user, schema, base_url or CATALOG["openai"]["base_url"], extra=extra
            )
        if provider == "anthropic":
            return claude.generate_json(api_key, model, system, user, schema, base_url or CATALOG["anthropic"]["base_url"])
    except GenerationError:
        raise
    except Exception as exc:
        raise GenerationError(redact(f"{type(exc).__name__}: {exc}", api_key)) from exc
    raise GenerationError(f"Unknown provider '{provider}'")


def list_models(
    provider: str, api_key: str, base_url: str = "", extra: dict[str, str] | None = None
) -> tuple[bool, list[str], str]:
    try:
        if provider == "gemini":
            models = gemini.list_models(api_key, base_url or CATALOG["gemini"]["base_url"])
        elif provider in {"openai", "custom"}:
            models = openai.list_models(api_key, base_url or CATALOG["openai"]["base_url"], extra)
        elif provider == "anthropic":
            models = claude.list_models(api_key, base_url or CATALOG["anthropic"]["base_url"])
        else:
            raise ProviderError(f"Unknown provider '{provider}'")
    except ProviderError:
        raise
    except Exception as exc:
        return False, [], redact(f"Could not list models: {exc}", api_key)
    return True, models, f"{len(models)} models available."
