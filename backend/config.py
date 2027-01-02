"""Settings, read from environment variables (or backend/.env)."""
import logging
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
load_dotenv(BASE_DIR / ".env")

_log = logging.getLogger("bugsense.config")

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{(ROOT_DIR / 'data' / 'bugsense.db').as_posix()}")
# true: create missing tables in the temporary dev database.
# Set false once the Database Engineer's database is connected.
AUTO_CREATE_TABLES = os.getenv("AUTO_CREATE_TABLES", "true").lower() == "true"
ENABLE_API_DOCS = os.getenv("ENABLE_API_DOCS", "true").lower() == "true"
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
CORS_ORIGINS = [o.strip() for o in os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads")))

SESSION_HOURS = int(os.getenv("SESSION_HOURS", "12"))
INVITATION_HOURS = 24          # fixed by the requirements
PASSWORD_RESET_MINUTES = 30

SMTP_HOST = os.getenv("SMTP_HOST", "")   # empty = print emails to the console (development)
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER or "no-reply@bugsense.local")

_WEAK_OTP_SECRETS = {
    "",
    "bugsense-local-dev-otp-secret",
    "bugsense-local-dev-otp-secret-not-for-production",
    "replace-with-strong-random-secret",
}
_configured_otp_secret = os.getenv("OTP_SECRET", "").strip()
if not _configured_otp_secret:
    # Generate a strong ephemeral secret rather than falling back to a committed static string
    OTP_SECRET = secrets.token_hex(32)
    _log.warning("OTP_SECRET is unset; generated an ephemeral per-process secret.")
else:
    OTP_SECRET = _configured_otp_secret
    if SMTP_HOST and (OTP_SECRET in _WEAK_OTP_SECRETS or len(OTP_SECRET) < 32):
        _log.warning(
            "Weak or placeholder OTP_SECRET detected while SMTP_HOST is enabled. "
            "Configure a strong 32+ character random OTP_SECRET for production."
        )

OTP_TTL_MINUTES = int(os.getenv("OTP_TTL_MINUTES", "10"))
OTP_MAX_ATTEMPTS = int(os.getenv("OTP_MAX_ATTEMPTS", "5"))
OTP_RESEND_COOLDOWN_SECONDS = int(os.getenv("OTP_RESEND_COOLDOWN_SECONDS", "60"))
CHALLENGE_TTL_MINUTES = int(os.getenv("CHALLENGE_TTL_MINUTES", "5"))
REQUIRE_REGISTRATION_OTP = os.getenv("REQUIRE_REGISTRATION_OTP", "true").lower() == "true"

# Only expose dev_otp in API response when explicitly opted in AND no SMTP host is configured
DEV_EXPOSE_OTP = (
    os.getenv("DEV_EXPOSE_OTP", "false").lower() == "true" and not SMTP_HOST
)
