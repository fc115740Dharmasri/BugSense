import hashlib
import hmac
import secrets
import time
from collections import defaultdict

from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError
from fastapi import HTTPException

from backend import config

_hasher = PasswordHasher()
_DUMMY_HASH = _hasher.hash("not-a-real-password")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    """Takes similar time whether or not the user exists."""
    try:
        _hasher.verify(password_hash or _DUMMY_HASH, password)
    except (Argon2Error, InvalidHashError):
        return False
    return password_hash is not None


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Only hashes of session / invitation / reset / challenge tokens are stored."""
    return hashlib.sha256(token.encode()).hexdigest()


def generate_otp() -> str:
    """Cryptographically secure 6-digit numeric OTP."""
    return f"{secrets.randbelow(900000) + 100000:06d}"


def hash_otp(email: str, purpose: str, otp: str, collaboration_id: int | None = None) -> str:
    """HMAC-SHA256 hash of a 6-digit OTP bound to recipient email, purpose, and team."""
    payload = f"{email.strip().lower()}:{purpose}:{collaboration_id or 0}:{otp.strip()}"
    return hmac.new(config.OTP_SECRET.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_otp_hash(
    email: str, purpose: str, otp: str, expected_hash: str, collaboration_id: int | None = None
) -> bool:
    candidate = hash_otp(email, purpose, otp, collaboration_id=collaboration_id)
    return hmac.compare_digest(candidate, expected_hash)


class RateLimiter:
    """In-memory limiter (one server process)."""

    def __init__(self, limit: int, window_seconds: int):
        self.limit, self.window = limit, window_seconds
        self.hits: dict[str, list[float]] = defaultdict(list)

    def check(self, key: str) -> None:
        now = time.monotonic()
        self.hits[key] = [t for t in self.hits[key] if now - t < self.window]
        if len(self.hits[key]) >= self.limit:
            raise HTTPException(429, "Too many attempts. Please try again later.")

    def add(self, key: str) -> None:
        self.hits[key].append(time.monotonic())

    def reset(self, key: str) -> None:
        self.hits.pop(key, None)
