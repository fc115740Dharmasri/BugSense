from datetime import timedelta

from sqlalchemy import delete

from backend.database import SessionLocal
from backend.models import utcnow
from backend.models.identity import (
    OtpVerification,
    PasswordResetToken,
    SharedLoginChallenge,
    UserSession,
)


def cleanup_expired_records():
    now = utcnow()
    otp_cutoff = now - timedelta(hours=24)

    with SessionLocal() as session:
        try:
            deleted_otps = session.execute(
                delete(OtpVerification).where(
                    OtpVerification.expires_at < otp_cutoff
                )
            ).rowcount

            deleted_sessions = session.execute(
                delete(UserSession).where(
                    UserSession.expires_at < now
                )
            ).rowcount

            deleted_reset_tokens = session.execute(
                delete(PasswordResetToken).where(
                    PasswordResetToken.expires_at < now
                )
            ).rowcount

            deleted_challenges = session.execute(
                delete(SharedLoginChallenge).where(
                    SharedLoginChallenge.expires_at < now
                )
            ).rowcount

            session.commit()

            return {
                "deleted_otps": deleted_otps,
                "deleted_sessions": deleted_sessions,
                "deleted_reset_tokens": deleted_reset_tokens,
                "deleted_challenges": deleted_challenges,
            }

        except Exception:
            session.rollback()
            raise


if __name__ == "__main__":
    result = cleanup_expired_records()
    print("BugSense cleanup completed")
    print(f"Expired OTP records deleted: {result['deleted_otps']}")
    print(f"Expired sessions deleted: {result['deleted_sessions']}")
    print(f"Expired password reset tokens deleted: {result['deleted_reset_tokens']}")
    print(f"Expired shared login challenges deleted: {result['deleted_challenges']}")
