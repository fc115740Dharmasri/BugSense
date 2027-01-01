"""SQLAlchemy ORM models for BugSense (Single Users, Collaboration Teams, 6-Digit OTP,
7 Seeded Project Categories, Projects, Members/Invitations, Bug Reports, Duplicate Matches,
and Notifications). All timestamps are stored in UTC.
"""
from datetime import datetime, timezone

from sqlalchemy import (Boolean, CheckConstraint, DateTime, Float, ForeignKey,
                        Index, Integer, String, Text, UniqueConstraint, text)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base

CATEGORIES = (
    "Firefox",
    "VS Code",
    "Apache",
    "Eclipse",
    "KDE",
    "Chromium",
    "Firefox for Android",
)

SUMMARY_ONLY_CATEGORIES = {"Apache", "Eclipse", "KDE"}
STATUSES = ("New", "Pending", "Duplicate")

# Authoritative 7 integrated NLP datasets (verified against data/ & src/detection/matching_config.json)
CATEGORY_CATALOG = (
    {
        "key": "firefox",
        "display_name": "Firefox",
        "description": "Submit and detect duplicate bug reports related to the Mozilla Firefox browser.",
        "similarity_threshold": 0.50,
        "has_descriptions": True,
        "relationship_type": "verified",
        "historical_report_count": 24226,
        "historical_verified_pair_count": 2108,
        "historical_predicted_pair_count": 0,
        "artifact_filename": "firefox_tfidf_vectorizer.joblib",
        "color_theme": "purple",
        "sort_order": 1,
    },
    {
        "key": "vscode",
        "display_name": "VS Code",
        "description": "Submit and detect duplicate bug reports related to Visual Studio Code.",
        "similarity_threshold": 0.50,
        "has_descriptions": True,
        "relationship_type": "verified",
        "historical_report_count": 32575,
        "historical_verified_pair_count": 371,
        "historical_predicted_pair_count": 0,
        "artifact_filename": "vscode_tfidf_vectorizer.joblib",
        "color_theme": "blue",
        "sort_order": 2,
    },
    {
        "key": "apache",
        "display_name": "Apache",
        "description": "Submit and detect duplicate bug reports related to Apache Software Foundation projects.",
        "similarity_threshold": 0.60,
        "has_descriptions": False,
        "relationship_type": "verified",
        "historical_report_count": 43988,
        "historical_verified_pair_count": 3613,
        "historical_predicted_pair_count": 0,
        "artifact_filename": "apache_tfidf_vectorizer.joblib",
        "color_theme": "green",
        "sort_order": 3,
    },
    {
        "key": "eclipse",
        "display_name": "Eclipse",
        "description": "Submit and detect duplicate bug reports related to the Eclipse IDE and platform.",
        "similarity_threshold": 0.70,
        "has_descriptions": False,
        "relationship_type": "verified",
        "historical_report_count": 503063,
        "historical_verified_pair_count": 52341,
        "historical_predicted_pair_count": 0,
        "artifact_filename": "eclipse_tfidf_vectorizer.joblib",
        "color_theme": "purple",
        "sort_order": 4,
    },
    {
        "key": "kde",
        "display_name": "KDE",
        "description": "Submit and detect duplicate bug reports related to the KDE desktop and applications.",
        "similarity_threshold": 0.65,
        "has_descriptions": False,
        "relationship_type": "verified",
        "historical_report_count": 363780,
        "historical_verified_pair_count": 81653,
        "historical_predicted_pair_count": 0,
        "artifact_filename": "kde_tfidf_vectorizer.joblib",
        "color_theme": "blue",
        "sort_order": 5,
    },
    {
        "key": "chromium",
        "display_name": "Chromium",
        "description": "Submit and detect duplicate bug reports related to the Google Chrome / Chromium browser.",
        "similarity_threshold": 0.50,
        "has_descriptions": True,
        "relationship_type": "predicted_unverified",
        "historical_report_count": 382911,
        "historical_verified_pair_count": 0,
        "historical_predicted_pair_count": 17783,
        "artifact_filename": "chromium_tfidf_vectorizer.joblib",
        "color_theme": "green",
        "sort_order": 6,
    },
    {
        "key": "firefox_android",
        "display_name": "Firefox for Android",
        "description": "Submit and detect duplicate bug reports related to Mozilla Firefox for Android.",
        "similarity_threshold": 0.70,
        "has_descriptions": True,
        "relationship_type": "verified",
        "historical_report_count": 24435,
        "historical_verified_pair_count": 1722,
        "historical_predicted_pair_count": 0,
        "artifact_filename": "firefox_android_tfidf_vectorizer.joblib",
        "color_theme": "purple",
        "sort_order": 7,
    },
)

KEY_TO_DISPLAY_CATEGORY = {item["key"]: item["display_name"] for item in CATEGORY_CATALOG}
DISPLAY_TO_KEY_CATEGORY = {item["display_name"].lower(): item["key"] for item in CATEGORY_CATALOG}


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ProjectCategory(Base):
    __tablename__ = "project_categories"
    __table_args__ = (
        CheckConstraint("similarity_threshold >= 0.0 AND similarity_threshold <= 1.0", name="ck_cat_threshold"),
        CheckConstraint("relationship_type IN ('verified', 'predicted_unverified')", name="ck_cat_rel_type"),
    )
    key: Mapped[str] = mapped_column(String(32), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(64), unique=True)
    description: Mapped[str] = mapped_column(Text)
    similarity_threshold: Mapped[float] = mapped_column(Float)
    has_descriptions: Mapped[bool] = mapped_column(Boolean, default=True)
    relationship_type: Mapped[str] = mapped_column(String(32), default="verified")
    historical_report_count: Mapped[int] = mapped_column(Integer, default=0)
    historical_verified_pair_count: Mapped[int] = mapped_column(Integer, default=0)
    historical_predicted_pair_count: Mapped[int] = mapped_column(Integer, default=0)
    artifact_filename: Mapped[str] = mapped_column(String(100))
    color_theme: Mapped[str] = mapped_column(String(20), default="purple")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("account_type IN ('single', 'collaboration_leader')", name="ck_user_account_type"),
    )
    user_id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)   # stored lowercase
    full_name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(254), unique=True)     # stored lowercase
    password_hash: Mapped[str] = mapped_column(String(255))
    account_type: Mapped[str] = mapped_column(String(24), default="single")
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    profile: Mapped["UserProfile"] = relationship(cascade="all, delete-orphan", uselist=False)
    collaboration: Mapped["CollaborationAccount | None"] = relationship(
        back_populates="leader", uselist=False
    )


class UserProfile(Base):
    __tablename__ = "user_profiles"
    profile_id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), unique=True)
    profile_picture: Mapped[str | None] = mapped_column(String(255))
    role: Mapped[str | None] = mapped_column(String(80))
    about_me: Mapped[str | None] = mapped_column(Text)


class CollaborationAccount(Base):
    __tablename__ = "collaboration_accounts"
    collaboration_id: Mapped[int] = mapped_column(primary_key=True)
    leader_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.user_id", ondelete="RESTRICT"), unique=True, index=True
    )
    team_name: Mapped[str] = mapped_column(String(150), default="")
    team_title: Mapped[str] = mapped_column(String(150), default="")
    team_description: Mapped[str] = mapped_column(Text, default="")
    team_picture: Mapped[str | None] = mapped_column(String(255), nullable=True)
    shared_username: Mapped[str] = mapped_column(String(64), unique=True)  # stored lowercase
    shared_password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    leader: Mapped[User] = relationship(back_populates="collaboration")
    members: Mapped[list["CollaborationMember"]] = relationship(
        back_populates="collaboration",
        cascade="all, delete-orphan",
        order_by="CollaborationMember.member_id",
    )


class CollaborationMember(Base):
    __tablename__ = "collaboration_members"
    __table_args__ = (
        CheckConstraint(
            "email_verified = 0 OR (email IS NOT NULL AND length(trim(email)) > 0)",
            name="ck_collab_member_verified_email",
        ),
        Index(
            "uq_collab_member_email",
            "collaboration_id",
            "email",
            unique=True,
            sqlite_where=text("email IS NOT NULL"),
            postgresql_where=text("email IS NOT NULL"),
        ),
        Index(
            "uq_collab_single_leader",
            "collaboration_id",
            unique=True,
            sqlite_where=text("is_leader = 1"),
            postgresql_where=text("is_leader = true"),
        ),
    )
    member_id: Mapped[int] = mapped_column(primary_key=True)
    collaboration_id: Mapped[int] = mapped_column(
        ForeignKey("collaboration_accounts.collaboration_id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str | None] = mapped_column(String(254), nullable=True)   # stored lowercase when set
    role: Mapped[str] = mapped_column(String(80), default="Member")         # free-text role
    is_leader: Mapped[bool] = mapped_column(Boolean, default=False)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    collaboration: Mapped[CollaborationAccount] = relationship(back_populates="members")


class OtpVerification(Base):
    __tablename__ = "otp_verifications"
    __table_args__ = (
        CheckConstraint(
            "purpose IN ('single_register', 'collab_leader_register', 'shared_login', "
            "'member_email_verify', 'password_reset')",
            name="ck_otp_purpose",
        ),
        Index("ix_otp_email_purpose", "email", "purpose", "created_at"),
    )
    otp_id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254))          # stored lowercase
    purpose: Mapped[str] = mapped_column(String(32))
    otp_hash: Mapped[str] = mapped_column(String(128))       # HMAC-SHA256 hex digest
    collaboration_id: Mapped[int | None] = mapped_column(
        ForeignKey("collaboration_accounts.collaboration_id", ondelete="CASCADE"), nullable=True
    )
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=5)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class SharedLoginChallenge(Base):
    __tablename__ = "shared_login_challenges"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    collaboration_id: Mapped[int] = mapped_column(
        ForeignKey("collaboration_accounts.collaboration_id", ondelete="CASCADE"), index=True
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (
        CheckConstraint(
            "category IN ('Firefox', 'VS Code', 'Apache', 'Eclipse', 'KDE', 'Chromium', 'Firefox for Android')",
            name="ck_project_category",
        ),
    )
    project_id: Mapped[int] = mapped_column(primary_key=True)
    project_name: Mapped[str] = mapped_column(String(120))   # deliberately NOT unique globally
    category: Mapped[str] = mapped_column(String(40))
    description: Mapped[str | None] = mapped_column(Text)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), index=True)
    collaboration_id: Mapped[int | None] = mapped_column(
        ForeignKey("collaboration_accounts.collaboration_id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    owner: Mapped[User] = relationship()


class ProjectMember(Base):
    __tablename__ = "project_members"
    __table_args__ = (
        UniqueConstraint("project_id", "user_id", name="uq_member"),
        CheckConstraint("project_role IN ('Owner', 'Member')", name="ck_member_role"),
    )
    membership_id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.project_id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), index=True)
    project_role: Mapped[str] = mapped_column(String(10))
    joined_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    user: Mapped[User] = relationship()


class ProjectInvitation(Base):
    __tablename__ = "project_invitations"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'accepted', 'cancelled', 'expired')", name="ck_invite_status"),
        Index("uq_pending_invite", "project_id", "invited_email", unique=True,
              sqlite_where=text("status = 'pending'"), postgresql_where=text("status = 'pending'")),
    )
    invitation_id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.project_id", ondelete="CASCADE"))
    invited_email: Mapped[str] = mapped_column(String(254))
    invited_by: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    invitation_token: Mapped[str] = mapped_column(String(64), unique=True)  # SHA-256 of the emailed token
    status: Mapped[str] = mapped_column(String(10), default="pending")
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    project: Mapped[Project] = relationship()
    inviter: Mapped[User] = relationship()


class BugReport(Base):
    __tablename__ = "bug_reports"
    __table_args__ = (
        CheckConstraint("detection_status IN ('New', 'Pending', 'Duplicate')", name="ck_bug_status"),
        Index("ix_bug_project_date", "project_id", "submitted_at"),
        {"sqlite_autoincrement": True},   # never reuse a report ID
    )
    bug_id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.project_id", ondelete="CASCADE"))
    submitted_by: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    submitted_by_member_email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    submitted_by_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    summary: Mapped[str] = mapped_column(String(500))
    description: Mapped[str] = mapped_column(Text, default="")
    submitted_at: Mapped[datetime] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime)
    detection_status: Mapped[str] = mapped_column(String(10), default="Pending")
    project: Mapped[Project] = relationship()
    submitter: Mapped[User] = relationship()


class DuplicateMatch(Base):
    __tablename__ = "duplicate_matches"
    __table_args__ = (
        UniqueConstraint("new_bug_id", "matched_bug_id", name="uq_match"),
        CheckConstraint("new_bug_id <> matched_bug_id", name="ck_no_self_match"),
    )
    match_id: Mapped[int] = mapped_column(primary_key=True)
    new_bug_id: Mapped[int] = mapped_column(ForeignKey("bug_reports.bug_id", ondelete="CASCADE"))
    matched_bug_id: Mapped[int] = mapped_column(ForeignKey("bug_reports.bug_id", ondelete="CASCADE"), index=True)
    similarity_score: Mapped[float] = mapped_column(Float)
    is_possible_duplicate: Mapped[bool] = mapped_column(Boolean)
    pair_source: Mapped[str] = mapped_column(String(36), default="user_report")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class UserSession(Base):
    __tablename__ = "user_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="CASCADE"), nullable=True, index=True
    )
    collaboration_id: Mapped[int | None] = mapped_column(
        ForeignKey("collaboration_accounts.collaboration_id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    is_team_leader: Mapped[bool] = mapped_column(Boolean, default=False)
    active_member_email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint(
            "type IN ('duplicate_found', 'project_invite', 'member_verified', 'system')",
            name="ck_notification_type",
        ),
    )
    notification_id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="CASCADE"), nullable=True, index=True
    )
    collaboration_id: Mapped[int | None] = mapped_column(
        ForeignKey("collaboration_accounts.collaboration_id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    type: Mapped[str] = mapped_column(String(32), default="system")
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text)
    link_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
