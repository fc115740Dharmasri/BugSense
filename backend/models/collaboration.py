"""Collaboration account and team member ORM models."""
from sqlalchemy import (
    Column,
    String,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    CheckConstraint,
    Index,
    func,
    text,
)
from sqlalchemy.orm import relationship

from backend.database import Base
from backend.models.identity import ID_TYPE


class CollaborationAccount(Base):
    __tablename__ = "collaboration_accounts"

    id = Column(ID_TYPE, primary_key=True, autoincrement=True)

    leader_user_id = Column(
        ID_TYPE,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
    )

    team_name = Column(String(150), nullable=False, default="", server_default="")
    title = Column(String(150), nullable=False, default="", server_default="")
    description = Column(Text, nullable=False, default="", server_default="")

    team_picture = Column(String(500), nullable=True)

    shared_username = Column(String(100), nullable=True)
    shared_password_hash = Column(String(255), nullable=True)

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

    leader = relationship(
        "User",
        back_populates="collaboration",
        foreign_keys=[leader_user_id],
    )
    members = relationship(
        "CollaborationMember",
        back_populates="collaboration",
        cascade="all, delete-orphan",
        order_by="CollaborationMember.id",
    )

    __table_args__ = (
        Index(
            "uq_collab_shared_username_lower",
            func.lower(shared_username),
            unique=True,
            sqlite_where=text("shared_username IS NOT NULL"),
            postgresql_where=text("shared_username IS NOT NULL"),
        ),
    )


class CollaborationMember(Base):
    __tablename__ = "collaboration_members"

    id = Column(ID_TYPE, primary_key=True, autoincrement=True)

    collaboration_id = Column(
        ID_TYPE,
        ForeignKey("collaboration_accounts.id", ondelete="CASCADE"),
        nullable=False,
    )

    user_id = Column(
        ID_TYPE,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    name = Column(String(150), nullable=False)
    email = Column(String(255), nullable=True)

    role = Column(
        String(80),
        nullable=False,
        default="Member",
        server_default="Member",
    )

    is_leader = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="0",
    )

    email_verified = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="0",
    )

    verified_at = Column(DateTime, nullable=True)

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
        back_populates="members",
        foreign_keys=[collaboration_id],
    )

    __table_args__ = (
        CheckConstraint(
            "length(trim(name)) > 0",
            name="ck_collab_member_name_not_empty",
        ),
        CheckConstraint(
            "email_verified = FALSE OR "
            "(email IS NOT NULL AND length(trim(email)) > 0)",
            name="ck_collab_member_verified_email",
        ),
        Index(
            "uq_collab_member_email_lower",
            "collaboration_id",
            func.lower(email),
            unique=True,
            sqlite_where=text("email IS NOT NULL"),
            postgresql_where=text("email IS NOT NULL"),
        ),
        Index(
            "uq_collab_one_leader",
            "collaboration_id",
            unique=True,
            sqlite_where=text("is_leader = 1"),
            postgresql_where=text("is_leader = TRUE"),
        ),
    )
