"""Password policy and salted scrypt hashing (standard library only)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import threading
import unicodedata
from functools import lru_cache

from app.core.errors import ValidationError

MIN_LENGTH = 10
MAX_LENGTH = 128
COMMON_PASSWORDS = frozenset({
    "1234567890", "password12", "password123", "password1234", "qwertyuiop", "administrator",
    "admin12345", "welcome123", "letmein123", "changeme123",
})

_N, _R, _P = 2**15, 8, 3
_KEY_LENGTH = 32
_MAX_MEMORY = 128 * 1024 * 1024
# Each hash is deliberately slow and uses about 32 MB, so limit how many run at once.
_HASH_SLOTS = threading.BoundedSemaphore(4)


def _derive(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    secret = unicodedata.normalize("NFKC", password).encode("utf-8")
    with _HASH_SLOTS:
        return hashlib.scrypt(secret, salt=salt, n=n, r=r, p=p, maxmem=_MAX_MEMORY, dklen=_KEY_LENGTH)


def validate_password(password: str, *identities: str) -> None:
    """Raise ValidationError if the password is too short, too long or easily guessed."""
    if not MIN_LENGTH <= len(password) <= MAX_LENGTH:
        raise ValidationError(f"Password must be {MIN_LENGTH} to {MAX_LENGTH} characters long")
    lowered = password.lower()
    if lowered in COMMON_PASSWORDS or lowered in {i.lower() for i in identities} or len(set(lowered)) < 4:
        raise ValidationError("Password is too easy to guess")


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = _derive(password, salt, _N, _R, _P)
    return "$".join(["scrypt", str(_N), str(_R), str(_P), base64.b64encode(salt).decode(), base64.b64encode(digest).decode()])


@lru_cache(maxsize=1)
def _placeholder_hash() -> str:
    return hash_password(secrets.token_urlsafe(32))


def verify_password(password: str, stored: str | None) -> bool:
    """Check a password. With no stored hash, do the same work so timing reveals nothing."""
    _, n, r, p, salt, digest = (stored or _placeholder_hash()).split("$")
    if len(password) > MAX_LENGTH:
        password = ""
    actual = _derive(password, base64.b64decode(salt), int(n), int(r), int(p))
    return hmac.compare_digest(actual, base64.b64decode(digest)) and stored is not None
