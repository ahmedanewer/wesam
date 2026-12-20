"""Secret handling for AI provider keys.

Keys are encrypted at rest with Fernet (AES-128-CBC + HMAC-SHA256). The master
key comes from Wesam_SECRET_KEY, or is generated once into
storage/secrets/master.key. If cryptography is unavailable we refuse to store
keys rather than writing them in plain text.
"""

from __future__ import annotations

import logging
import os
import stat
from pathlib import Path

log = logging.getLogger(__name__)

try:  # pragma: no cover - exercised by tests when the dependency is present
    from cryptography.fernet import Fernet, InvalidToken

    CRYPTO_AVAILABLE = True
except Exception:  # pragma: no cover
    Fernet = None  # type: ignore[assignment]
    InvalidToken = Exception  # type: ignore[assignment,misc]
    CRYPTO_AVAILABLE = False


class SecretBoxError(RuntimeError):
    """Raised when a secret cannot be stored or read safely."""


def _write_private(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "wb") as handle:
        handle.write(data)
    try:
        os.chmod(tmp, stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass  # Windows without ACL support: the file is still outside the repo
    tmp.replace(path)


class SecretBox:
    """Encrypt and decrypt provider API keys."""

    def __init__(self, secrets_dir: Path, secret_key: str | None = None) -> None:
        if not CRYPTO_AVAILABLE:
            raise SecretBoxError(
                "The 'cryptography' package is not installed, so API keys cannot be stored safely. "
                "Run: pip install -r requirements.txt"
            )
        self._key_path = secrets_dir / "master.key"
        if secret_key:
            key = secret_key.encode("utf-8")
            if len(key) != 44:
                raise SecretBoxError(
                    "Wesam_SECRET_KEY must be a 44 character url-safe base64 key. "
                    "Generate one with: python -c \"from cryptography.fernet import Fernet;print(Fernet.generate_key().decode())\""
                )
        elif self._key_path.exists():
            key = self._key_path.read_bytes().strip()
        else:
            key = Fernet.generate_key()
            _write_private(self._key_path, key)
            log.info("generated a new master key at %s", self._key_path)
        try:
            self._fernet = Fernet(key)
        except Exception as exc:  # malformed key material
            raise SecretBoxError(f"Invalid master key: {exc}") from exc

    def encrypt(self, plaintext: str) -> str:
        if not plaintext:
            raise SecretBoxError("empty key")
        return self._fernet.encrypt(plaintext.encode("utf-8")).decode("ascii")

    def decrypt(self, token: str) -> str:
        try:
            return self._fernet.decrypt(token.encode("ascii")).decode("utf-8")
        except InvalidToken as exc:
            raise SecretBoxError(
                "Stored key cannot be decrypted with the current master key. "
                "Remove the provider and save the key again."
            ) from exc


def mask_key(secret: str) -> str:
    """Never show a key in full: last four characters only."""
    cleaned = (secret or "").strip()
    if not cleaned:
        return ""
    if len(cleaned) <= 4:
        return "*" * len(cleaned)
    return f"{'*' * 8}{cleaned[-4:]}"


def redact(text: str, secret: str | None) -> str:
    """Strip a known key out of anything we are about to log or return."""
    if not secret:
        return text
    return text.replace(secret, mask_key(secret))
