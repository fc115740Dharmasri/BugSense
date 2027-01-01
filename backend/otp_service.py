"""6-digit Email OTP generation, storage (HMAC-hashed), delivery, and single-use verification."""
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend import config, emailer, security
from backend.models import OtpVerification, utcnow

otp_send_limiter = security.RateLimiter(limit=15, window_seconds=15 * 60)

_SUBJECTS = {
    "single_register": "Your BugSense Email Verification OTP",
    "collab_leader_register": "Verify Team Leader Email — BugSense Collaboration",
    "shared_login": "Your BugSense Shared Account Login OTP",
    "member_email_verify": "Verify Your BugSense Team Member Email",
    "password_reset": "Your BugSense Password Reset OTP",
}


def issue_otp(
    db: Session,
    *,
    email: str,
    purpose: str,
    collaboration_id: int | None = None,
    enforce_cooldown: bool = True,
) -> tuple[str, int]:
    """Generate, persist (hashed), and email a 6-digit OTP. Returns (raw_otp, expires_in_seconds)."""
    normalized_email = email.strip().lower()
    now = utcnow()
    otp_send_limiter.check(f"{normalized_email}:{purpose}")

    if enforce_cooldown and config.OTP_RESEND_COOLDOWN_SECONDS > 0:
        latest = db.scalar(
            select(OtpVerification)
            .where(
                OtpVerification.email == normalized_email,
                OtpVerification.purpose == purpose,
                OtpVerification.collaboration_id == collaboration_id,
                OtpVerification.consumed_at.is_(None),
            )
            .order_by(OtpVerification.created_at.desc())
            .limit(1)
        )
        if latest is not None:
            elapsed = (now - latest.created_at).total_seconds()
            if elapsed < config.OTP_RESEND_COOLDOWN_SECONDS:
                wait = int(config.OTP_RESEND_COOLDOWN_SECONDS - elapsed) + 1
                raise HTTPException(
                    429, f"Please wait {wait} seconds before requesting another OTP."
                )

    # Invalidate older unconsumed OTPs for this flow + purge expired rows
    db.execute(
        delete(OtpVerification).where(
            (OtpVerification.expires_at < now)
            | (
                (OtpVerification.email == normalized_email)
                & (OtpVerification.purpose == purpose)
                & (OtpVerification.collaboration_id == collaboration_id)
                & OtpVerification.consumed_at.is_(None)
            )
        )
    )

    code = security.generate_otp()
    ttl_seconds = config.OTP_TTL_MINUTES * 60
    row = OtpVerification(
        email=normalized_email,
        purpose=purpose,
        otp_hash=security.hash_otp(normalized_email, purpose, code, collaboration_id=collaboration_id),
        collaboration_id=collaboration_id,
        attempts=0,
        max_attempts=config.OTP_MAX_ATTEMPTS,
        expires_at=now + timedelta(seconds=ttl_seconds),
        created_at=now,
    )
    db.add(row)
    db.commit()
    otp_send_limiter.add(f"{normalized_email}:{purpose}")

    subject = _SUBJECTS.get(purpose, "Your BugSense Verification OTP")
    body = (
        f"Your 6-digit BugSense verification code is: {code}\n\n"
        f"This code expires in {config.OTP_TTL_MINUTES} minutes. "
        f"Do not share this code with anyone."
    )
    emailer.send_email(normalized_email, subject, body)
    return code, ttl_seconds


def verify_and_consume_otp(
    db: Session,
    *,
    email: str,
    purpose: str,
    otp: str,
    collaboration_id: int | None = None,
) -> None:
    """Validate a 6-digit OTP against the latest active hashed record and consume it atomically."""
    normalized_email = email.strip().lower()
    cleaned_otp = str(otp or "").strip()
    if len(cleaned_otp) != 6 or not cleaned_otp.isdigit():
        raise HTTPException(400, "Invalid OTP. Please enter the 6-digit verification code.")

    now = utcnow()
    record = db.scalar(
        select(OtpVerification)
        .where(
            OtpVerification.email == normalized_email,
            OtpVerification.purpose == purpose,
            OtpVerification.collaboration_id == collaboration_id,
            OtpVerification.consumed_at.is_(None),
        )
        .order_by(OtpVerification.created_at.desc())
        .limit(1)
    )
    if record is None or record.expires_at <= now:
        raise HTTPException(400, "OTP has expired or was not found. Please request a new code.")

    if record.attempts >= record.max_attempts:
        raise HTTPException(429, "Too many failed OTP attempts. Please request a new code.")

    if not security.verify_otp_hash(
        normalized_email, purpose, cleaned_otp, record.otp_hash, collaboration_id=collaboration_id
    ):
        record.attempts += 1
        db.commit()
        remaining = max(0, record.max_attempts - record.attempts)
        if remaining == 0:
            raise HTTPException(429, "Too many failed OTP attempts. Please request a new code.")
        raise HTTPException(400, "Invalid OTP. Please enter the correct 6-digit code.")

    record.consumed_at = now
    db.flush()
