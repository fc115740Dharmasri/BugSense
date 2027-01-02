"""Identity, sessions, 6-digit email OTP, password reset, and shared login challenge models."""
from sqlalchemy import (
    BigInteger,
    Integer,
    String,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    CheckConstraint,
    Index,
    Column,
    func,
)
from sqlalchemy.orm import relationship

from backend.database import Base


ID_TYPE = BigInteger().with_variant(Integer, "sqlite")


class User(Base):
    __tablename__ = "users"

    id = Column(ID_TYPE, primary_key=True, autoincrement=True)
    username = Column(String(100), nullable=False)
    full_name = Column(String(150), nullable=False)
    email = Column(String(255), nullable=False)
    password_hash = Column(String(255), nullable=False)

    account_type = Column(
        String(30),
        nullable=False,
        default="single",
        server_default="single",
    )

    role = Column(
        String(80),
        nullable=False,
        default="Developer",
        server_default="Developer",
    )

    about = Column(Text, nullable=False, default="", server_default="")
    avatar_url = Column(String(500), nullable=True)

    email_verified = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="0",
    )

    email_verified_at = Column(DateTime, nullable=True)

    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    collaboration = relationship(
        "CollaborationAccount",
        back_populates="leader",
        uselist=False,
        foreign_keys="CollaborationAccount.leader_user_id",
    )

    __table_args__ = (
        CheckConstraint(
            "account_type IN ('single', 'collaboration_leader')",
            name="ck_users_account_type",
        ),
        Index(
            "uq_users_username_lower",
            func.lower(username),
            unique=True,
        ),
        Index(
            "uq_users_email_lower",
            func.lower(email),
            unique=True,
        ),
    )


class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(ID_TYPE, primary_key=True, autoincrement=True)

    token_jti = Column(String(255), nullable=False, unique=True)

    user_id = Column(
        ID_TYPE,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
    )

    collaboration_id = Column(
        ID_TYPE,
        ForeignKey("collaboration_accounts.id", ondelete="CASCADE"),
        nullable=True,
    )

    is_team_leader = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="0",
    )

    active_member_email = Column(String(255), nullable=True)

    expires_at = Column(DateTime, nullable=False)
    revoked_at = Column(DateTime, nullable=True)

    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "user_id IS NOT NULL OR collaboration_id IS NOT NULL",
            name="ck_sessions_owner_required",
        ),
        Index(
            "idx_sessions_collab_member",
            "collaboration_id",
            func.lower(active_member_email),
        ),
        Index(
            "idx_sessions_expires",
            "expires_at",
        ),
    )


class OtpVerification(Base):
    __tablename__ = "otp_verifications"

    id = Column(ID_TYPE, primary_key=True, autoincrement=True)

    email = Column(String(255), nullable=False)
    purpose = Column(String(50), nullable=False)
    otp_hash = Column(String(255), nullable=False)

    collaboration_id = Column(
        ID_TYPE,
        ForeignKey("collaboration_accounts.id", ondelete="CASCADE"),
        nullable=True,
    )

    attempts = Column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    max_attempts = Column(
        Integer,
        nullable=False,
        default=5,
        server_default="5",
    )

    expires_at = Column(DateTime, nullable=False)
    consumed_at = Column(DateTime, nullable=True)

    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "purpose IN ("
            "'single_register', 'collab_leader_register', 'shared_login', "
            "'member_email_verify', 'password_reset', "
            "'registration', 'collaboration_invitation'"
            ")",
            name="ck_otp_purpose",
        ),
        CheckConstraint(
            "attempts >= 0",
            name="ck_otp_attempts_nonnegative",
        ),
        CheckConstraint(
            "max_attempts >= 1",
            name="ck_otp_max_attempts_positive",
        ),
        Index(
            "idx_otp_lookup",
            func.lower(email),
            "purpose",
            "created_at",
        ),
        Index(
            "idx_otp_expires",
            "expires_at",
        ),
    )


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    token_hash = Column(String(64), primary_key=True)
    user_id = Column(
        ID_TYPE,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )


class SharedLoginChallenge(Base):
    __tablename__ = "shared_login_challenges"

    token_hash = Column(String(64), primary_key=True)
    collaboration_id = Column(
        ID_TYPE,
        ForeignKey("collaboration_accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
