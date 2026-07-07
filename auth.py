"""Şifre hashleme ve doğrulama."""

from __future__ import annotations

import hashlib
import secrets


def hash_password(password: str) -> str:
    """Şifreyi tuzlu PBKDF2 hash olarak döndürür."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return f"{salt}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Girilen şifreyi kayıtlı hash ile karşılaştırır."""
    try:
        salt, digest = stored_hash.split("$", 1)
    except ValueError:
        return False

    check = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return secrets.compare_digest(check.hex(), digest)
