from datetime import datetime, timedelta, timezone

from sqlalchemy import delete

from backend.database import SessionLocal
from backend.models.identity import OtpVerification, UserSession


def cleanup_expired_records():
    now = datetime.now(timezone.utc)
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

            session.commit()

            return {
                "deleted_otps": deleted_otps,
                "deleted_sessions": deleted_sessions,
            }

        except Exception:
            session.rollback()
            raise


if __name__ == "__main__":
    result = cleanup_expired_records()
    print("BugSense cleanup completed")
    print(f"Expired OTP records deleted: {result['deleted_otps']}")
    print(f"Expired sessions deleted: {result['deleted_sessions']}")
