"""AI configuration: encryption at rest, masking, save/test/remove."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from backend.config import SETTINGS
from backend.security import SecretBox, mask_key


def test_mask_key_never_reveals_the_key():
    assert mask_key("sk-super-secret-value") == "********alue"
    assert "super" not in mask_key("sk-super-secret-value")
    assert mask_key("abc") == "***"


def test_secret_box_roundtrip(tmp_path: Path):
    box = SecretBox(tmp_path)
    token = box.encrypt("sk-test-1234567890")
    assert "sk-test" not in token
    assert box.decrypt(token) == "sk-test-1234567890"

    # A second box with the same key file can read it back.
    again = SecretBox(tmp_path)
    assert again.decrypt(token) == "sk-test-1234567890"


def test_save_provider_stores_ciphertext(client):
    response = client.post(
        "/api/settings/ai",
        json={
            "provider": "gemini",
            "purpose": "planning",
            "api_key": "AIzaTESTKEY1234567890",
            "model": "gemini-3.6-flash",
            "base_url": "",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["masked_key"] == "********7890"
    assert "AIzaTESTKEY" not in response.text

    # The database must not contain the plaintext key.
    with sqlite3.connect(SETTINGS.database_path) as conn:
        rows = conn.execute("SELECT key_ciphertext, key_last4 FROM ai_providers").fetchall()
    assert rows
    for ciphertext, last4 in rows:
        assert "AIzaTESTKEY" not in ciphertext
        assert last4 == "7890"

    listed = client.get("/api/settings/ai").json()["providers"]
    entry = next(item for item in listed if item["provider"] == "gemini")
    assert entry["masked_key"] == "********7890"
    assert entry["model"] == "gemini-3.6-flash"


def test_save_provider_rejects_short_key(client):
    response = client.post(
        "/api/settings/ai",
        json={"provider": "openai", "purpose": "planning", "api_key": "short", "model": "gpt-x"},
    )
    assert response.status_code == 400


def test_save_provider_rejects_custom_without_base_url(client):
    response = client.post(
        "/api/settings/ai",
        json={"provider": "custom", "purpose": "planning", "api_key": "abcdefghij", "model": "m"},
    )
    assert response.status_code == 400
    assert "base URL" in response.json()["error"]


def test_test_connection_uses_stored_key(client, monkeypatch):
    import backend.api.settings as settings_api

    calls = {}

    def fake_test(provider, api_key, model, base_url="", extra=None):
        calls["provider"] = provider
        calls["api_key"] = api_key
        calls["model"] = model
        calls["extra"] = extra
        return True, f"Connected to {provider}."

    monkeypatch.setattr(settings_api.provider_manager, "test_connection", fake_test)
    response = client.post("/api/settings/ai/test", json={"provider": "gemini", "purpose": "planning"})
    assert response.status_code == 200
    assert response.json()["ok"] is True
    assert calls["api_key"] == "AIzaTESTKEY1234567890"
    assert calls["model"] == "gemini-3.6-flash"
    assert calls["extra"] == {}


def test_test_connection_surfaces_real_errors(client, monkeypatch):
    import backend.api.settings as settings_api

    monkeypatch.setattr(
        settings_api.provider_manager,
        "test_connection",
        lambda provider, api_key, model, base_url="", extra=None: (
            False,
            "Connection failed: HTTP 400: API key not valid.",
        ),
    )
    response = client.post("/api/settings/ai/test", json={"provider": "gemini", "purpose": "planning"})
    assert response.status_code == 200
    assert response.json()["ok"] is False
    assert "API key not valid" in response.json()["message"]


def test_remove_provider(client):
    response = client.delete("/api/settings/ai/gemini?purpose=planning")
    assert response.status_code == 200
    assert client.get("/api/settings/ai").json()["providers"] == []
    assert client.delete("/api/settings/ai/gemini?purpose=planning").status_code == 404


def test_catalog_lists_all_providers(client):
    body = client.get("/api/settings/ai/catalog").json()
    ids = {item["id"] for item in body["providers"]}
    assert {"gemini", "openai", "anthropic", "custom"} <= ids
    assert {item["id"] for item in body["purposes"]} == {"planning", "vision"}


def test_open_provider_layer(client):
    catalog = client.get("/api/settings/ai/catalog").json()
    providers = {item["id"]: item for item in catalog["providers"]}
    assert "OpenAI-compatible" in providers["custom"]["label"]
    assert providers["custom"]["supports_headers"] is True
    preset_ids = {preset["id"] for preset in catalog["presets"]}
    assert {"openrouter", "groq", "deepseek", "together", "ollama"} <= preset_ids
    for preset in catalog["presets"]:
        assert preset["base_url"].startswith("http")


def test_any_openai_compatible_endpoint_with_headers(client):
    response = client.post(
        "/api/settings/ai",
        json={
            "provider": "custom",
            "purpose": "planning",
            "api_key": "sk-or-v1-test-key-abcdef",
            "model": "vendor/some-model:v2",
            "base_url": "https://openrouter.ai/api/v1",
            "extra_headers": {"HTTP-Referer": "http://localhost:8000", "X-Title": "Wesam"},
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["has_headers"] is True
    assert body["header_names"] == ["HTTP-Referer", "X-Title"]
    assert "openrouter" not in body["masked_key"]

    listed = client.get("/api/settings/ai").json()["providers"]
    entry = next(item for item in listed if item["provider"] == "custom")
    assert "localhost" not in str(entry)
    with sqlite3.connect(SETTINGS.database_path) as conn:
        row = conn.execute(
            "SELECT headers_ciphertext FROM ai_providers WHERE provider = 'custom'"
        ).fetchone()
    assert row and "localhost" not in row[0]


def test_stored_headers_are_used_for_requests(client, monkeypatch):
    import backend.api.settings as settings_api

    seen = {}

    def fake_test(provider, api_key, model, base_url="", extra=None):
        seen["extra"] = extra
        return True, "ok"

    monkeypatch.setattr(settings_api.provider_manager, "test_connection", fake_test)
    response = client.post("/api/settings/ai/test", json={"provider": "custom", "purpose": "planning"})
    assert response.status_code == 200
    assert seen["extra"] == {"HTTP-Referer": "http://localhost:8000", "X-Title": "Wesam"}


def test_headers_cannot_override_host(client):
    response = client.post(
        "/api/settings/ai",
        json={
            "provider": "custom",
            "purpose": "vision",
            "api_key": "sk-test-key-123456",
            "model": "m",
            "base_url": "https://example.com/v1",
            "extra_headers": {"Host": "evil.example", "X-Real": "yes"},
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["header_names"] == ["X-Real"]


def test_editor_works_without_any_key(client, sample_video):
    """No provider configured: the assistant refuses, editing and export still work."""
    for row in client.get("/api/settings/ai").json()["providers"]:
        client.delete(f"/api/settings/ai/{row['provider']}?purpose={row['purpose']}")
    project = client.post("/api/projects", json={"name": "No key project"}).json()
    with open(sample_video, "rb") as handle:
        asset = client.post(
            f"/api/projects/{project['id']}/assets",
            files={"file": ("clip.mp4", handle, "video/mp4")},
        ).json()
    client.post(
        f"/api/projects/{project['id']}/edit/segments",
        json={"asset_id": asset["id"], "start": 0.0, "end": 1.0},
    )
    blocked = client.post(f"/api/projects/{project['id']}/assistant/plan", json={"instruction": "make it vertical"})
    assert blocked.status_code == 400
    started = client.post(f"/api/projects/{project['id']}/export")
    assert started.status_code == 202
