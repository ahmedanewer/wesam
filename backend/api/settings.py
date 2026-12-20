"""AI configuration: save, test, list and remove provider keys.

Keys are encrypted before they touch the database and are never returned in
full. Logs only ever carry the masked form.
"""

from __future__ import annotations

import json
import logging
import os

from fastapi import APIRouter, HTTPException

from ..ai import provider_manager
from ..config import SETTINGS
from ..models import ProviderSave, ProviderTest
from ..security import SecretBoxError, mask_key
from .deps import db, secret_box

router = APIRouter(prefix="/settings", tags=["settings"])
log = logging.getLogger(__name__)

# Optional first-run path: a key exported in .env is usable without saving it in
# the UI. It is never written to the database and cannot be read back.
ENV_KEYS = {
    "gemini": "GEMINI_API_KEY",
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
}


HEADER_DENYLIST = {"host", "content-length", "transfer-encoding", "connection"}


def _clean_headers(headers: dict[str, str] | None) -> dict[str, str]:
    if not headers:
        return {}
    cleaned: dict[str, str] = {}
    for name, value in list(headers.items())[:20]:
        key = str(name).strip()
        if not key or key.lower() in HEADER_DENYLIST:
            continue
        if len(key) > 80 or len(str(value)) > 500:
            raise HTTPException(status_code=400, detail=f"Header '{key[:20]}' is too long.")
        cleaned[key] = str(value)
    return cleaned


def _encrypt_headers(headers: dict[str, str]) -> str:
    if not headers:
        return ""
    return secret_box().encrypt(json.dumps(headers, ensure_ascii=False))


def _decrypt_headers(row: dict | None) -> dict[str, str]:
    raw = (row or {}).get("headers_ciphertext") or ""
    if not raw:
        return {}
    try:
        data = json.loads(secret_box().decrypt(raw))
        return {str(k): str(v) for k, v in data.items()} if isinstance(data, dict) else {}
    except Exception:
        log.warning("stored extra headers for %s could not be decrypted", (row or {}).get("provider"))
        return {}


def env_key(provider: str) -> str | None:
    name = ENV_KEYS.get(provider)
    if not name:
        return None
    value = (os.environ.get(name) or "").strip()
    return value or None


def _public(row: dict) -> dict:
    header_names = sorted(_decrypt_headers(row).keys())
    return {
        "provider": row["provider"],
        "purpose": row["purpose"],
        "label": provider_manager.CATALOG.get(row["provider"], {}).get("label", row["provider"]),
        "model": row["model"],
        "base_url": row["base_url"],
        "masked_key": ("*" * 8 + row["key_last4"]) if row["key_last4"] else "",
        "has_headers": bool(header_names),
        "header_names": header_names,
        "last_test_at": row["last_test_at"],
        "last_test_ok": None if row["last_test_ok"] is None else bool(row["last_test_ok"]),
        "last_test_message": row["last_test_message"],
        "updated_at": row["updated_at"],
    }


@router.get("/ai/catalog")
def ai_catalog() -> dict:
    return {
        "providers": provider_manager.catalog(),
        "presets": provider_manager.presets(),
        "purposes": [{"id": key, "label": value} for key, value in provider_manager.PURPOSES.items()],
        "configured": len(db().list_providers()),
    }


@router.get("/ai")
def list_ai() -> dict:
    rows = db().list_providers()
    providers = [_public(row) for row in rows]
    stored = {row["provider"] for row in rows if row["purpose"] == "planning"}
    for provider in ENV_KEYS:
        if provider in stored:
            continue
        key = env_key(provider)
        if not key:
            continue
        providers.append(
            {
                "provider": provider,
                "purpose": "planning",
                "label": provider_manager.CATALOG.get(provider, {}).get("label", provider),
                "model": "",
                "base_url": "",
                "masked_key": f"{ENV_KEYS[provider]} (from .env)",
                "last_test_at": None,
                "last_test_ok": None,
                "last_test_message": "",
                "updated_at": "",
                "read_only": True,
            }
        )
    return {"providers": providers}


@router.post("/ai", status_code=201)
def save_ai(payload: ProviderSave) -> dict:
    try:
        provider_manager.validate(
            payload.provider, payload.purpose, payload.api_key, payload.base_url, payload.model
        )
        ciphertext = secret_box().encrypt(payload.api_key.strip())
        headers_ciphertext = _encrypt_headers(_clean_headers(payload.extra_headers))
    except provider_manager.ProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SecretBoxError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    row = db().upsert_provider(
        provider=payload.provider,
        purpose=payload.purpose,
        model=payload.model.strip(),
        base_url=payload.base_url.strip(),
        key_ciphertext=ciphertext,
        key_last4=payload.api_key.strip()[-4:],
        headers_ciphertext=headers_ciphertext,
    )
    db().log_activity("ai.save", f"{payload.provider}/{payload.purpose}")
    log.info("saved AI provider %s for %s (key %s)", payload.provider, payload.purpose, mask_key(payload.api_key))
    return _public(row)


@router.post("/ai/test")
def test_ai(payload: ProviderTest) -> dict:
    """Test with the posted key, or with the stored key when none is posted."""
    api_key = (payload.api_key or "").strip()
    model = payload.model.strip()
    base_url = payload.base_url.strip()
    stored = db().get_provider(payload.provider, payload.purpose)

    extra = _clean_headers(payload.extra_headers)
    if not api_key:
        if stored:
            try:
                api_key = secret_box().decrypt(stored["key_ciphertext"])
            except SecretBoxError as exc:
                raise HTTPException(status_code=500, detail=str(exc)) from exc
            model = model or stored["model"]
            base_url = base_url or stored["base_url"]
            if not extra:
                extra = _decrypt_headers(stored)
        else:
            api_key = env_key(payload.provider) or ""
            if not api_key:
                raise HTTPException(status_code=400, detail="No saved key for this provider. Enter a key first.")
            if not model:
                suggestions = provider_manager.CATALOG.get(payload.provider, {}).get("suggested_models") or []
                model = suggestions[0] if suggestions else ""

    if not api_key:
        raise HTTPException(status_code=400, detail="Enter an API key to test.")

    ok, message = provider_manager.test_connection(payload.provider, api_key, model, base_url, extra)
    if stored:
        db().record_test(payload.provider, payload.purpose, ok, message)
    db().log_activity("ai.test", f"{payload.provider}: {'ok' if ok else 'failed'}")
    return {"ok": ok, "message": message, "provider": payload.provider, "model": model}


@router.get("/ai/models")
def ai_models(provider: str, purpose: str = "planning") -> dict:
    stored = db().get_provider(provider, purpose)
    api_key = ""
    base_url = ""
    if stored:
        try:
            api_key = secret_box().decrypt(stored["key_ciphertext"])
        except SecretBoxError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        base_url = stored["base_url"]
    else:
        api_key = env_key(provider) or ""
        if not api_key:
            catalog_entry = provider_manager.CATALOG.get(provider, {})
            return {
                "ok": False,
                "models": catalog_entry.get("suggested_models", []),
                "message": "Save a key for this provider to load its live model list.",
            }
    extra = _decrypt_headers(stored) if stored else {}
    ok, models, message = provider_manager.list_models(provider, api_key, base_url, extra)
    return {"ok": ok, "models": models, "message": message}


@router.delete("/ai/{provider}")
def remove_ai(provider: str, purpose: str = "planning") -> dict:
    if not db().delete_provider(provider, purpose):
        raise HTTPException(status_code=404, detail="No saved key for that provider.")
    db().log_activity("ai.remove", f"{provider}/{purpose}")
    return {"deleted": True, "provider": provider, "purpose": purpose}


@router.get("/app")
def app_settings() -> dict:
    return {
        "storage_dir": str(SETTINGS.storage_dir),
        "database": str(SETTINGS.database_path),
        "max_upload_mb": SETTINGS.max_upload_mb,
        "max_video_minutes": SETTINGS.max_video_minutes,
        "whisper_model": SETTINGS.whisper_model,
        "allowed_video": list(SETTINGS.allowed_video_ext),
        "allowed_audio": list(SETTINGS.allowed_audio_ext),
        "allowed_image": list(SETTINGS.allowed_image_ext),
    }
