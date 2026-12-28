"""How the backend maps to the database. The Database Engineer owns the database
itself; if their table or column names differ, only this file changes.
See DATABASE_CONTRACT.md. All timestamps are UTC.
"""
from datetime import datetime, timezone

from sqlalchemy import (Boolean, CheckConstraint, DateTime, Float, ForeignKey,
                        Index, String, Text, UniqueConstraint, text)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base

CATEGORIES = ("Firefox", "VS Code")
STATUSES = ("New", "Pending", "Duplicate")


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"
    user_id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(30), unique=True)   # stored lowercase
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True)     # stored lowercase
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    profile: Mapped["UserProfile"] = relationship(cascade="all, delete-orphan", uselist=False)


class UserProfile(Base):
    __tablename__ = "user_profiles"
    profile_id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), unique=True)
    profile_picture: Mapped[str | None] = mapped_column(String(255))
    role: Mapped[str | None] = mapped_column(String(50))
    about_me: Mapped[str | None] = mapped_column(Text)


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (CheckConstraint("category IN ('Firefox', 'VS Code')", name="ck_project_category"),)
    project_id: Mapped[int] = mapped_column(primary_key=True)
    project_name: Mapped[str] = mapped_column(String(100))   # deliberately NOT unique
    category: Mapped[str] = mapped_column(String(20))
    description: Mapped[str | None] = mapped_column(Text)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), index=True)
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
        # only one pending invitation per email per project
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
    summary: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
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
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class UserSession(Base):
    __tablename__ = "user_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
