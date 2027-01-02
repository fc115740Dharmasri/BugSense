"""Bug report, duplicate detection run, duplicate match, and notification ORM models."""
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
)
from sqlalchemy.orm import relationship

from backend.database import Base
from backend.models.identity import ID_TYPE


class BugReport(Base):
    __tablename__ = "bug_reports"

    id = Column(ID_TYPE, primary_key=True, autoincrement=True)

    report_code = Column(String(24), nullable=False, unique=True)

    project_id = Column(
        ID_TYPE,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )

    category_key = Column(
        String(50),
        ForeignKey("project_categories.key", ondelete="RESTRICT"),
        nullable=False,
    )

    submitted_by_user_id = Column(
        ID_TYPE,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    submitted_by_member_email = Column(String(255), nullable=True)
    submitted_by_name = Column(String(150), nullable=True)

    summary = Column(String(500), nullable=False)

    description = Column(
        Text,
        nullable=False,
        default="",
        server_default="",
    )

    status = Column(
        String(20),
        nullable=False,
        default="Pending",
        server_default="Pending",
    )

    detection_status = Column(
        String(32),
        nullable=False,
        default="pending",
        server_default="pending",
    )

    top_similarity_score = Column(Numeric(5, 4), nullable=True)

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

    project = relationship("Project", foreign_keys=[project_id])
    submitter = relationship("User", foreign_keys=[submitted_by_user_id])

    __table_args__ = (
        CheckConstraint(
            "length(trim(summary)) > 0",
            name="ck_report_summary",
        ),
        CheckConstraint(
            "status IN ('New', 'Pending', 'Duplicate')",
            name="ck_report_status",
        ),
        CheckConstraint(
            "detection_status IN "
            "('pending', 'possible_duplicate', 'no_strong_match')",
            name="ck_report_detection_status",
        ),
        CheckConstraint(
            "top_similarity_score IS NULL OR "
            "top_similarity_score BETWEEN 0.0 AND 1.0",
            name="ck_report_similarity",
        ),
        Index(
            "idx_reports_project_cat_status",
            "project_id",
            "category_key",
            "status",
            "created_at",
        ),
        Index(
            "idx_reports_category_created",
            "category_key",
            "created_at",
        ),
        {"sqlite_autoincrement": True},
    )


class DuplicateDetectionRun(Base):
    __tablename__ = "duplicate_detection_runs"

    id = Column(ID_TYPE, primary_key=True, autoincrement=True)

    bug_report_id = Column(
        ID_TYPE,
        ForeignKey("bug_reports.id", ondelete="CASCADE"),
        nullable=False,
    )

    category_key = Column(
        String(50),
        ForeignKey("project_categories.key", ondelete="RESTRICT"),
        nullable=False,
    )

    status = Column(String(32), nullable=False)

    threshold_used = Column(Numeric(5, 4), nullable=False)

    top_k = Column(
        SmallInteger,
        nullable=False,
        default=5,
        server_default="5",
    )

    num_candidates = Column(Integer, nullable=False)

    top_score = Column(
        Numeric(5, 4),
        nullable=False,
        default=0.0,
        server_default="0.0",
    )

    is_latest = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="1",
    )

    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    matches = relationship(
        "DuplicateMatch",
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="DuplicateMatch.rank_position",
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('possible_duplicate', 'no_strong_match')",
            name="ck_run_status",
        ),
        CheckConstraint(
            "threshold_used BETWEEN 0.0 AND 1.0",
            name="ck_run_threshold",
        ),
        CheckConstraint(
            "top_k >= 1",
            name="ck_run_top_k",
        ),
        CheckConstraint(
            "num_candidates >= 0",
            name="ck_run_candidates",
        ),
        CheckConstraint(
            "top_score BETWEEN 0.0 AND 1.0",
            name="ck_run_top_score",
        ),
        Index(
            "idx_runs_bug_latest",
            "bug_report_id",
            "is_latest",
        ),
    )


class DuplicateMatch(Base):
    __tablename__ = "duplicate_matches"

    id = Column(ID_TYPE, primary_key=True, autoincrement=True)

    run_id = Column(
        ID_TYPE,
        ForeignKey("duplicate_detection_runs.id", ondelete="CASCADE"),
        nullable=False,
    )

    query_bug_id = Column(
        ID_TYPE,
        ForeignKey("bug_reports.id", ondelete="CASCADE"),
        nullable=False,
    )

    matched_bug_id = Column(
        ID_TYPE,
        ForeignKey("bug_reports.id", ondelete="CASCADE"),
        nullable=True,
    )

    matched_historical_issue_id = Column(String(64), nullable=True)

    matched_historical_summary = Column(String(500), nullable=True)

    category_key = Column(
        String(50),
        ForeignKey("project_categories.key", ondelete="RESTRICT"),
        nullable=False,
    )

    similarity_score = Column(Numeric(5, 4), nullable=False)

    similarity_percent = Column(SmallInteger, nullable=False)

    rank_position = Column(SmallInteger, nullable=False)

    is_possible_duplicate = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="1",
    )

    pair_source = Column(
        String(36),
        nullable=False,
        default="user_report",
        server_default="user_report",
    )

    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    run = relationship(
        "DuplicateDetectionRun",
        back_populates="matches",
        foreign_keys=[run_id],
    )

    __table_args__ = (
        UniqueConstraint(
            "run_id",
            "rank_position",
            name="uq_match_run_rank",
        ),
        CheckConstraint(
            "similarity_score > 0.0 AND similarity_score <= 1.0",
            name="ck_match_score",
        ),
        CheckConstraint(
            "similarity_percent BETWEEN 0 AND 100",
            name="ck_match_percent",
        ),
        CheckConstraint(
            "rank_position BETWEEN 1 AND 20",
            name="ck_match_rank",
        ),
        CheckConstraint(
            "matched_bug_id IS NULL OR matched_bug_id <> query_bug_id",
            name="ck_no_self_match",
        ),
        CheckConstraint(
            "(matched_bug_id IS NOT NULL AND "
            "matched_historical_issue_id IS NULL) OR "
            "(matched_bug_id IS NULL AND "
            "matched_historical_issue_id IS NOT NULL)",
            name="ck_match_target_xor",
        ),
        CheckConstraint(
            "pair_source IN "
            "('user_report', 'historical_verified', "
            "'historical_predicted_unverified')",
            name="ck_match_pair_source",
        ),
        Index(
            "idx_matches_query_score",
            "query_bug_id",
            "similarity_score",
        ),
    )


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(ID_TYPE, primary_key=True, autoincrement=True)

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

    type = Column(String(32), nullable=False)

    title = Column(String(160), nullable=False)

    body = Column(
        Text,
        nullable=False,
        default="",
        server_default="",
    )

    link_path = Column(String(255), nullable=True)

    is_read = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="0",
    )

    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "user_id IS NOT NULL OR collaboration_id IS NOT NULL",
            name="ck_notification_owner",
        ),
        CheckConstraint(
            "type IN "
            "('duplicate_found', 'project_invite', "
            "'member_verified', 'system')",
            name="ck_notification_type",
        ),
        Index(
            "idx_notifications_unread",
            "user_id",
            "collaboration_id",
            "is_read",
            "created_at",
        ),
    )
