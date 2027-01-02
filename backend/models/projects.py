"""Project category, project workspace, project membership, and invitation ORM models."""
from sqlalchemy import (
    Column,
    String,
    Text,
    Boolean,
    DateTime,
    Integer,
    SmallInteger,
    Numeric,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint,
    Index,
    func,
    text,
)
from sqlalchemy.orm import relationship

from backend.database import Base
from backend.models.constants import KEY_TO_DISPLAY_CATEGORY
from backend.models.identity import ID_TYPE


class ProjectCategory(Base):
    __tablename__ = "project_categories"

    key = Column(String(50), primary_key=True)
    display_name = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=False)

    similarity_threshold = Column(Numeric(5, 4), nullable=False)

    has_descriptions = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="0",
    )

    relationship_type = Column(String(30), nullable=False)

    historical_report_count = Column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    verified_pair_count = Column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    predicted_pair_count = Column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    artifact_filename = Column(String(255), nullable=False)
    color_theme = Column(
        String(30),
        nullable=False,
        default="purple",
        server_default="purple",
    )

    sort_order = Column(
        SmallInteger,
        nullable=False,
        default=0,
        server_default="0",
    )

    __table_args__ = (
        CheckConstraint(
            "similarity_threshold >= 0 AND similarity_threshold <= 1",
            name="ck_category_threshold_range",
        ),
        CheckConstraint(
            "relationship_type IN ('verified', 'predicted_unverified')",
            name="ck_category_relationship_type",
        ),
        CheckConstraint(
            "historical_report_count >= 0",
            name="ck_category_report_count",
        ),
        CheckConstraint(
            "verified_pair_count >= 0",
            name="ck_category_verified_pairs",
        ),
        CheckConstraint(
            "predicted_pair_count >= 0",
            name="ck_category_predicted_pairs",
        ),
    )


class Project(Base):
    __tablename__ = "projects"

    id = Column(ID_TYPE, primary_key=True, autoincrement=True)

    project_code = Column(String(50), nullable=False, unique=True)
    name = Column(String(150), nullable=False)

    category_key = Column(
        String(50),
        ForeignKey("project_categories.key", ondelete="RESTRICT"),
        nullable=False,
    )

    description = Column(Text, nullable=True)

    owner_user_id = Column(
        ID_TYPE,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    collaboration_id = Column(
        ID_TYPE,
        ForeignKey("collaboration_accounts.id", ondelete="CASCADE"),
        nullable=True,
    )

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

    owner = relationship("User", foreign_keys=[owner_user_id])
    category_ref = relationship("ProjectCategory", foreign_keys=[category_key])

    @property
    def category_display(self) -> str:
        return KEY_TO_DISPLAY_CATEGORY.get(self.category_key, self.category_key)

    __table_args__ = (
        CheckConstraint(
            "length(trim(name)) > 0",
            name="ck_project_name_not_empty",
        ),
        Index(
            "uq_single_project_name_lower",
            "owner_user_id",
            func.lower(name),
            unique=True,
            sqlite_where=text("collaboration_id IS NULL"),
            postgresql_where=text("collaboration_id IS NULL"),
        ),
        Index(
            "uq_collab_project_name_lower",
            "collaboration_id",
            func.lower(name),
            unique=True,
            sqlite_where=text("collaboration_id IS NOT NULL"),
            postgresql_where=text("collaboration_id IS NOT NULL"),
        ),
    )


class ProjectMember(Base):
    __tablename__ = "project_members"

    id = Column(ID_TYPE, primary_key=True, autoincrement=True)

    project_id = Column(
        ID_TYPE,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )

    user_id = Column(
        ID_TYPE,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    role = Column(
        String(30),
        nullable=False,
        default="Member",
        server_default="Member",
    )

    joined_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    user = relationship("User", foreign_keys=[user_id])

    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "user_id",
            name="uq_project_member_user",
        ),
        CheckConstraint(
            "role IN ('Owner', 'Member')",
            name="ck_project_member_role",
        ),
    )


class ProjectInvitation(Base):
    __tablename__ = "project_invitations"

    id = Column(ID_TYPE, primary_key=True, autoincrement=True)

    project_id = Column(
        ID_TYPE,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )

    invited_by_user_id = Column(
        ID_TYPE,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    email = Column(String(255), nullable=False)
    token_hash = Column(String(255), nullable=False, unique=True)

    status = Column(
        String(30),
        nullable=False,
        default="pending",
        server_default="pending",
    )

    expires_at = Column(DateTime, nullable=False)
    accepted_at = Column(DateTime, nullable=True)

    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    project = relationship("Project", foreign_keys=[project_id])
    inviter = relationship("User", foreign_keys=[invited_by_user_id])

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'accepted', 'cancelled', 'revoked', 'expired')",
            name="ck_project_invitation_status",
        ),
        Index(
            "idx_invitations_project_email_status",
            "project_id",
            func.lower(email),
            "status",
        ),
    )
