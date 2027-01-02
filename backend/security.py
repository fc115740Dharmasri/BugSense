import hashlib
import hmac
import secrets
import threading
import time
from collections import defaultdict

from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError
from fastapi import HTTPException, Request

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


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "-"


class RateLimiter:
    """Thread-safe, memory-bounded in-memory rate limiter (single server process)."""

    def __init__(self, limit: int, window_seconds: int, max_keys: int = 10_000):
        self.limit = limit
        self.window = window_seconds
        self.max_keys = max_keys
        self.hits: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def _prune_locked(self, now: float) -> None:
        if len(self.hits) <= self.max_keys:
            return
        expired = [
            k for k, timestamps in self.hits.items()
            if not any(now - t < self.window for t in timestamps)
        ]
        for k in expired:
            self.hits.pop(k, None)
        if len(self.hits) > self.max_keys:
            overflow = len(self.hits) - self.max_keys
            for k in list(self.hits.keys())[:overflow]:
                self.hits.pop(k, None)

    def check(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            recent = [t for t in self.hits.get(key, ()) if now - t < self.window]
            if recent:
                self.hits[key] = recent
            else:
                self.hits.pop(key, None)
            if len(recent) >= self.limit:
                raise HTTPException(429, "Too many attempts. Please try again later.")

    def add(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            self._prune_locked(now)
            self.hits[key].append(now)

    def hit(self, key: str) -> None:
        """Atomically check limit and record one request."""
        now = time.monotonic()
        with self._lock:
            recent = [t for t in self.hits.get(key, ()) if now - t < self.window]
            if len(recent) >= self.limit:
                self.hits[key] = recent
                raise HTTPException(429, "Too many attempts. Please try again later.")
            self._prune_locked(now)
            recent.append(now)
            self.hits[key] = recent

    def reset(self, key: str) -> None:
        with self._lock:
            self.hits.pop(key, None)
