
"""create initial database schema

Revision ID: f1d268b3861d
Revises:
Create Date: 2026-12-31 11:11:17.322107
"""

from typing import Sequence, Union
from decimal import Decimal

from alembic import op
import sqlalchemy as sa


# Revision identifiers
revision: str = "f1d268b3861d"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all BugSense database tables, indexes, seed data and triggers."""

    # =========================================================
    # 1. PROJECT CATEGORIES
    # =========================================================

    op.create_table(
        "project_categories",
        sa.Column("key", sa.String(50), primary_key=True),
        sa.Column("display_name", sa.String(100), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("similarity_threshold", sa.Numeric(5, 4), nullable=False),
        sa.Column("has_descriptions", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("relationship_type", sa.String(30), nullable=False),
        sa.Column("historical_report_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("verified_pair_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("predicted_pair_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("artifact_filename", sa.String(255), nullable=False),
        sa.Column("color_theme", sa.String(30), server_default="purple", nullable=False),
        sa.Column("sort_order", sa.SmallInteger(), server_default="0", nullable=False),
        sa.CheckConstraint(
            "relationship_type IN ('verified', 'predicted_unverified')",
            name="ck_category_relationship_type"
        ),
        sa.CheckConstraint("historical_report_count >= 0", name="ck_category_report_count"),
        sa.CheckConstraint("verified_pair_count >= 0", name="ck_category_verified_pairs"),
        sa.CheckConstraint("predicted_pair_count >= 0", name="ck_category_predicted_pairs"),
        sa.CheckConstraint(
            "similarity_threshold >= 0 AND similarity_threshold <= 1",
            name="ck_category_threshold_range"
        ),
    )

    # =========================================================
    # 2. USERS
    # =========================================================

    ID_TYPE = sa.BigInteger().with_variant(sa.Integer(), "sqlite")

    op.create_table(
        "users",
        sa.Column("id", ID_TYPE, primary_key=True, autoincrement=True),
        sa.Column("username", sa.String(100), nullable=False),
        sa.Column("full_name", sa.String(150), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("account_type", sa.String(30), server_default="single", nullable=False),
        sa.Column("role", sa.String(50), server_default="Developer", nullable=False),
        sa.Column("about", sa.Text(), server_default="", nullable=False),
        sa.Column("avatar_url", sa.String(500), nullable=True),
        sa.Column("email_verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("email_verified_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
        sa.CheckConstraint(
            "account_type IN ('single', 'collaboration_leader')",
            name="ck_users_account_type"
        ),
    )

    # =========================================================
    # 3. COLLABORATION ACCOUNTS
    # =========================================================

    op.create_table(
        "collaboration_accounts",
        sa.Column("id", ID_TYPE, primary_key=True, autoincrement=True),
        sa.Column("leader_user_id", ID_TYPE, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, unique=True),
        sa.Column("team_name", sa.String(150), server_default="", nullable=False),
        sa.Column("title", sa.String(150), server_default="", nullable=False),
        sa.Column("description", sa.Text(), server_default="", nullable=False),
        sa.Column("team_picture", sa.String(500), nullable=True),
        sa.Column("shared_username", sa.String(100), nullable=True),
        sa.Column("shared_password_hash", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
    )

    # =========================================================
    # 4. COLLABORATION MEMBERS
    # =========================================================

    op.create_table(
        "collaboration_members",
        sa.Column("id", ID_TYPE, primary_key=True, autoincrement=True),
        sa.Column("collaboration_id", ID_TYPE, sa.ForeignKey("collaboration_accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", ID_TYPE, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("role", sa.String(50), server_default="Member", nullable=False),
        sa.Column("is_leader", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("email_verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("verified_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
        sa.CheckConstraint("length(trim(name)) > 0", name="ck_collab_member_name_not_empty"),
        sa.CheckConstraint(
            "email_verified = FALSE OR (email IS NOT NULL AND length(trim(email)) > 0)",
            name="ck_collab_member_verified_email"
        ),
    )

    op.create_index(
        "uq_collab_one_leader",
        "collaboration_members",
        ["collaboration_id"],
        unique=True,
        sqlite_where=sa.text("is_leader = 1"),
        postgresql_where=sa.text("is_leader = TRUE"),
    )

    # =========================================================
    # 5. NOTIFICATIONS
    # =========================================================

    op.create_table(
        "notifications",
        sa.Column("id", ID_TYPE, primary_key=True, autoincrement=True),
        sa.Column("user_id", ID_TYPE, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
        sa.Column("collaboration_id", ID_TYPE, sa.ForeignKey("collaboration_accounts.id", ondelete="CASCADE"), nullable=True),
        sa.Column("type", sa.String(32), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("body", sa.Text(), server_default="", nullable=False),
        sa.Column("link_path", sa.String(255), nullable=True),
        sa.Column("is_read", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
        sa.CheckConstraint(
            "type IN ('duplicate_found', 'project_invite', 'member_verified', 'system')",
            name="ck_notification_type"
        ),
        sa.CheckConstraint(
            "user_id IS NOT NULL OR collaboration_id IS NOT NULL",
            name="ck_notification_owner"
        ),
    )

    op.create_index(
        "idx_notifications_unread",
        "notifications",
        ["user_id", "collaboration_id", "is_read", "created_at"]
    )

    # =========================================================
    # 6. OTP VERIFICATIONS
    # =========================================================

    op.create_table(
        "otp_verifications",
        sa.Column("id", ID_TYPE, primary_key=True, autoincrement=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("purpose", sa.String(50), nullable=False),
        sa.Column("otp_hash", sa.String(255), nullable=False),
        sa.Column("collaboration_id", ID_TYPE, sa.ForeignKey("collaboration_accounts.id", ondelete="CASCADE"), nullable=True),
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("max_attempts", sa.Integer(), server_default="5", nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("consumed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
        sa.CheckConstraint(
            "purpose IN ('registration', 'password_reset', 'collaboration_invitation')",
            name="ck_otp_purpose"
        ),
        sa.CheckConstraint("attempts >= 0", name="ck_otp_attempts_nonnegative"),
        sa.CheckConstraint("max_attempts >= 1", name="ck_otp_max_attempts_positive"),
    )

    op.create_index("idx_otp_expires", "otp_verifications", ["expires_at"])

    # =========================================================
    # 7. PROJECTS
    # =========================================================

    op.create_table(
        "projects",
        sa.Column("id", ID_TYPE, primary_key=True, autoincrement=True),
        sa.Column("project_code", sa.String(50), nullable=False, unique=True),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("category_key", sa.String(50), sa.ForeignKey("project_categories.key", ondelete="RESTRICT"), nullable=False),
        sa.Column("owner_user_id", ID_TYPE, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("collaboration_id", ID_TYPE, sa.ForeignKey("collaboration_accounts.id", ondelete="CASCADE"), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
        sa.CheckConstraint("length(trim(name)) > 0", name="ck_project_name_not_empty"),
    )

    # =========================================================
    # 8. USER SESSIONS
    # =========================================================

    op.create_table(
        "user_sessions",
        sa.Column("id", ID_TYPE, primary_key=True, autoincrement=True),
        sa.Column("token_jti", sa.String(255), nullable=False, unique=True),
        sa.Column("user_id", ID_TYPE, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
        sa.Column("collaboration_id", ID_TYPE, sa.ForeignKey("collaboration_accounts.id", ondelete="CASCADE"), nullable=True),
        sa.Column("is_team_leader", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("active_member_email", sa.String(255), nullable=True),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("revoked_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
        sa.CheckConstraint(
            "user_id IS NOT NULL OR collaboration_id IS NOT NULL",
            name="ck_sessions_owner_required"
        ),
    )

    op.create_index("idx_sessions_expires", "user_sessions", ["expires_at"])

    # =========================================================
    # 9. BUG REPORTS
    # =========================================================

    op.create_table(
        "bug_reports",
        sa.Column("id", ID_TYPE, primary_key=True, autoincrement=True),
        sa.Column("report_code", sa.String(24), nullable=False, unique=True),
        sa.Column("project_id", ID_TYPE, sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category_key", sa.String(50), sa.ForeignKey("project_categories.key", ondelete="RESTRICT"), nullable=False),
        sa.Column("submitted_by_user_id", ID_TYPE, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("submitted_by_member_email", sa.String(255), nullable=True),
        sa.Column("summary", sa.String(500), nullable=False),
        sa.Column("description", sa.Text(), server_default="", nullable=False),
        sa.Column("status", sa.String(20), server_default="Pending", nullable=False),
        sa.Column("detection_status", sa.String(32), server_default="pending", nullable=False),
        sa.Column("top_similarity_score", sa.Numeric(5, 4), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
        sa.CheckConstraint(
            "status IN ('New', 'Pending', 'Duplicate')",
            name="ck_report_status"
        ),
        sa.CheckConstraint(
            "detection_status IN ('pending', 'possible_duplicate', 'no_strong_match')",
            name="ck_report_detection_status"
        ),
        sa.CheckConstraint("length(trim(summary)) > 0", name="ck_report_summary"),
        sa.CheckConstraint(
            "top_similarity_score IS NULL OR top_similarity_score BETWEEN 0.0 AND 1.0",
            name="ck_report_similarity"
        ),
    )

    op.create_index(
        "idx_reports_project_cat_status",
        "bug_reports",
        ["project_id", "category_key", "status", "created_at"]
    )
    op.create_index(
        "idx_reports_category_created",
        "bug_reports",
        ["category_key", "created_at"]
    )

    # =========================================================
    # 10. PROJECT INVITATIONS
    # =========================================================

    op.create_table(
        "project_invitations",
        sa.Column("id", ID_TYPE, primary_key=True, autoincrement=True),
        sa.Column("project_id", ID_TYPE, sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("invited_by_user_id", ID_TYPE, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("token_hash", sa.String(255), nullable=False, unique=True),
        sa.Column("status", sa.String(30), server_default="pending", nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("accepted_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending', 'accepted', 'revoked', 'expired')",
            name="ck_project_invitation_status"
        ),
    )

    # =========================================================
    # 11. PROJECT MEMBERS
    # =========================================================

    op.create_table(
        "project_members",
        sa.Column("id", ID_TYPE, primary_key=True, autoincrement=True),
        sa.Column("project_id", ID_TYPE, sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", ID_TYPE, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(30), server_default="Member", nullable=False),
        sa.Column("joined_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
        sa.CheckConstraint("role IN ('Owner', 'Member')", name="ck_project_member_role"),
        sa.UniqueConstraint("project_id", "user_id", name="uq_project_member_user"),
    )

    # =========================================================
    # 12. DUPLICATE DETECTION RUNS
    # =========================================================

    op.create_table(
        "duplicate_detection_runs",
        sa.Column("id", ID_TYPE, primary_key=True, autoincrement=True),
        sa.Column("bug_report_id", ID_TYPE, sa.ForeignKey("bug_reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category_key", sa.String(50), sa.ForeignKey("project_categories.key", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("threshold_used", sa.Numeric(5, 4), nullable=False),
        sa.Column("top_k", sa.SmallInteger(), server_default="5", nullable=False),
        sa.Column("num_candidates", sa.Integer(), nullable=False),
        sa.Column("top_score", sa.Numeric(5, 4), server_default="0.0", nullable=False),
        sa.Column("is_latest", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
        sa.CheckConstraint(
            "status IN ('possible_duplicate', 'no_strong_match')",
            name="ck_run_status"
        ),
        sa.CheckConstraint("threshold_used BETWEEN 0.0 AND 1.0", name="ck_run_threshold"),
        sa.CheckConstraint("top_k >= 1", name="ck_run_top_k"),
        sa.CheckConstraint("num_candidates >= 0", name="ck_run_candidates"),
        sa.CheckConstraint("top_score BETWEEN 0.0 AND 1.0", name="ck_run_top_score"),
    )

    op.create_index(
        "idx_runs_bug_latest",
        "duplicate_detection_runs",
        ["bug_report_id", "is_latest"]
    )

    # =========================================================
    # 13. DUPLICATE MATCHES
    # =========================================================

    op.create_table(
        "duplicate_matches",
        sa.Column("id", ID_TYPE, primary_key=True, autoincrement=True),
        sa.Column("run_id", ID_TYPE, sa.ForeignKey("duplicate_detection_runs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("query_bug_id", ID_TYPE, sa.ForeignKey("bug_reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("matched_bug_id", ID_TYPE, sa.ForeignKey("bug_reports.id", ondelete="CASCADE"), nullable=True),
        sa.Column("matched_historical_issue_id", sa.String(64), nullable=True),
        sa.Column("matched_historical_summary", sa.String(500), nullable=True),
        sa.Column("category_key", sa.String(50), sa.ForeignKey("project_categories.key", ondelete="RESTRICT"), nullable=False),
        sa.Column("similarity_score", sa.Numeric(5, 4), nullable=False),
        sa.Column("similarity_percent", sa.SmallInteger(), nullable=False),
        sa.Column("rank_position", sa.SmallInteger(), nullable=False),
        sa.Column("is_possible_duplicate", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("pair_source", sa.String(36), server_default="user_report", nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=False),
        sa.CheckConstraint(
            "pair_source IN ('user_report', 'historical_verified', 'historical_predicted_unverified')",
            name="ck_match_pair_source"
        ),
        sa.CheckConstraint(
            "(matched_bug_id IS NOT NULL AND matched_historical_issue_id IS NULL) OR "
            "(matched_bug_id IS NULL AND matched_historical_issue_id IS NOT NULL)",
            name="ck_match_target_xor"
        ),
        sa.CheckConstraint(
            "matched_bug_id IS NULL OR matched_bug_id <> query_bug_id",
            name="ck_no_self_match"
        ),
        sa.CheckConstraint("similarity_score > 0.0 AND similarity_score <= 1.0", name="ck_match_score"),
        sa.CheckConstraint("similarity_percent BETWEEN 1 AND 100", name="ck_match_percent"),
        sa.CheckConstraint("rank_position BETWEEN 1 AND 20", name="ck_match_rank"),
        sa.UniqueConstraint("run_id", "rank_position", name="uq_match_run_rank"),
    )

    op.create_index(
        "idx_matches_query_score",
        "duplicate_matches",
        ["query_bug_id", "similarity_score"]
    )

    # =========================================================
    # 14. MANUAL EXPRESSION-BASED INDEXES
    # =========================================================

    op.create_index(
        "uq_users_username_lower",
        "users",
        [sa.text("lower(username)")],
        unique=True
    )

    op.create_index(
        "uq_users_email_lower",
        "users",
        [sa.text("lower(email)")],
        unique=True
    )

    op.create_index(
        "idx_sessions_collab_member",
        "user_sessions",
        ["collaboration_id", sa.text("lower(active_member_email)")]
    )

    op.create_index(
        "idx_otp_lookup",
        "otp_verifications",
        [sa.text("lower(email)"), "purpose", "created_at"]
    )

    op.create_index(
        "uq_collab_shared_username_lower",
        "collaboration_accounts",
        [sa.text("lower(shared_username)")],
        unique=True,
        sqlite_where=sa.text("shared_username IS NOT NULL"),
        postgresql_where=sa.text("shared_username IS NOT NULL")
    )

    op.create_index(
        "uq_collab_member_email_lower",
        "collaboration_members",
        ["collaboration_id", sa.text("lower(email)")],
        unique=True,
        sqlite_where=sa.text("email IS NOT NULL"),
        postgresql_where=sa.text("email IS NOT NULL")
    )

    op.create_index(
        "uq_single_project_name_lower",
        "projects",
        ["owner_user_id", sa.text("lower(name)")],
        unique=True,
        sqlite_where=sa.text("collaboration_id IS NULL"),
        postgresql_where=sa.text("collaboration_id IS NULL")
    )

    op.create_index(
        "uq_collab_project_name_lower",
        "projects",
        ["collaboration_id", sa.text("lower(name)")],
        unique=True,
        sqlite_where=sa.text("collaboration_id IS NOT NULL"),
        postgresql_where=sa.text("collaboration_id IS NOT NULL")
    )

    op.create_index(
        "idx_invitations_project_email_status",
        "project_invitations",
        ["project_id", sa.text("lower(email)"), "status"]
    )

    # =========================================================
    # 15. SEED PROJECT CATEGORIES
    # =========================================================

    categories = sa.table(
        "project_categories",
        sa.column("key", sa.String),
        sa.column("display_name", sa.String),
        sa.column("description", sa.Text),
        sa.column("similarity_threshold", sa.Numeric(5, 4)),
        sa.column("has_descriptions", sa.Boolean),
        sa.column("relationship_type", sa.String),
        sa.column("historical_report_count", sa.Integer),
        sa.column("verified_pair_count", sa.Integer),
        sa.column("predicted_pair_count", sa.Integer),
        sa.column("artifact_filename", sa.String),
        sa.column("color_theme", sa.String),
        sa.column("sort_order", sa.SmallInteger),
    )

    op.bulk_insert(
        categories,
        [
            {
                "key": "firefox",
                "display_name": "Firefox",
                "description": "Submit and detect duplicate bug reports related to the Mozilla Firefox browser.",
                "similarity_threshold": Decimal("0.5000"),
                "has_descriptions": True,
                "relationship_type": "verified",
                "historical_report_count": 24226,
                "verified_pair_count": 2108,
                "predicted_pair_count": 0,
                "artifact_filename": "firefox_tfidf_vectorizer.joblib",
                "color_theme": "purple",
                "sort_order": 1,
            },
            {
                "key": "vscode",
                "display_name": "VS Code",
                "description": "Submit and detect duplicate bug reports related to Visual Studio Code.",
                "similarity_threshold": Decimal("0.5000"),
                "has_descriptions": True,
                "relationship_type": "verified",
                "historical_report_count": 32575,
                "verified_pair_count": 371,
                "predicted_pair_count": 0,
                "artifact_filename": "vscode_tfidf_vectorizer.joblib",
                "color_theme": "blue",
                "sort_order": 2,
            },
            {
                "key": "apache",
                "display_name": "Apache",
                "description": "Submit and detect duplicate bug reports related to Apache Software Foundation projects.",
                "similarity_threshold": Decimal("0.6000"),
                "has_descriptions": False,
                "relationship_type": "verified",
                "historical_report_count": 43988,
                "verified_pair_count": 3613,
                "predicted_pair_count": 0,
                "artifact_filename": "apache_tfidf_vectorizer.joblib",
                "color_theme": "green",
                "sort_order": 3,
            },
            {
                "key": "eclipse",
                "display_name": "Eclipse",
                "description": "Submit and detect duplicate bug reports related to the Eclipse IDE and platform.",
                "similarity_threshold": Decimal("0.7000"),
                "has_descriptions": False,
                "relationship_type": "verified",
                "historical_report_count": 503063,
                "verified_pair_count": 52341,
                "predicted_pair_count": 0,
                "artifact_filename": "eclipse_tfidf_vectorizer.joblib",
                "color_theme": "purple",
                "sort_order": 4,
            },
            {
                "key": "kde",
                "display_name": "KDE",
                "description": "Submit and detect duplicate bug reports related to the KDE desktop and applications.",
                "similarity_threshold": Decimal("0.6500"),
                "has_descriptions": False,
                "relationship_type": "verified",
                "historical_report_count": 363780,
                "verified_pair_count": 81653,
                "predicted_pair_count": 0,
                "artifact_filename": "kde_tfidf_vectorizer.joblib",
                "color_theme": "blue",
                "sort_order": 5,
            },
            {
                "key": "chromium",
                "display_name": "Chromium",
                "description": "Submit and detect duplicate bug reports related to the Google Chrome / Chromium browser.",
                "similarity_threshold": Decimal("0.5000"),
                "has_descriptions": True,
                "relationship_type": "predicted_unverified",
                "historical_report_count": 382911,
                "verified_pair_count": 0,
                "predicted_pair_count": 17783,
                "artifact_filename": "chromium_tfidf_vectorizer.joblib",
                "color_theme": "green",
                "sort_order": 6,
            },
            {
                "key": "firefox_android",
                "display_name": "Firefox for Android",
                "description": "Submit and detect duplicate bug reports related to Mozilla Firefox for Android.",
                "similarity_threshold": Decimal("0.7000"),
                "has_descriptions": True,
                "relationship_type": "verified",
                "historical_report_count": 24435,
                "verified_pair_count": 1722,
                "predicted_pair_count": 0,
                "artifact_filename": "firefox_android_tfidf_vectorizer.joblib",
                "color_theme": "purple",
                "sort_order": 7,
            },
        ]
    )

    # =========================================================
    # 16. TEAM LEADER PROTECTION TRIGGERS
    # =========================================================

    dialect = op.get_bind().dialect.name

    if dialect == "sqlite":

        # A leader cannot be deleted individually.
        # When the entire collaboration account is deleted,
        # its parent row is already gone during CASCADE processing.
        # Therefore, the leader member can be deleted by CASCADE.

        op.execute("""
            CREATE TRIGGER trg_prevent_leader_delete
            BEFORE DELETE ON collaboration_members
            FOR EACH ROW
            WHEN OLD.is_leader = 1
              AND EXISTS (
                  SELECT 1
                  FROM collaboration_accounts
                  WHERE id = OLD.collaboration_id
              )
            BEGIN
                SELECT RAISE(ABORT, 'Team leader cannot be deleted.');
            END;
        """)

        # A team leader cannot be demoted.

        op.execute("""
            CREATE TRIGGER trg_prevent_leader_demotion
            BEFORE UPDATE OF is_leader ON collaboration_members
            FOR EACH ROW
            WHEN OLD.is_leader = 1 AND NEW.is_leader = 0
            BEGIN
                SELECT RAISE(ABORT, 'Team leader cannot be demoted.');
            END;
        """)

    elif dialect == "postgresql":

        # Shared function for both leader protection triggers.

        op.execute("""
            CREATE OR REPLACE FUNCTION prevent_team_leader_removal()
            RETURNS TRIGGER AS $$
            BEGIN

                IF TG_OP = 'DELETE'
                   AND OLD.is_leader = TRUE
                   AND EXISTS (
                       SELECT 1
                       FROM collaboration_accounts
                       WHERE id = OLD.collaboration_id
                   )
                THEN
                    RAISE EXCEPTION 'Team leader cannot be deleted.';
                END IF;

                IF TG_OP = 'UPDATE'
                   AND OLD.is_leader = TRUE
                   AND NEW.is_leader = FALSE
                THEN
                    RAISE EXCEPTION 'Team leader cannot be demoted.';
                END IF;

                IF TG_OP = 'DELETE' THEN
                    RETURN OLD;
                ELSE
                    RETURN NEW;
                END IF;

            END;
            $$ LANGUAGE plpgsql;
        """)

        op.execute("""
            CREATE TRIGGER trg_prevent_leader_delete
            BEFORE DELETE ON collaboration_members
            FOR EACH ROW
            EXECUTE FUNCTION prevent_team_leader_removal();
        """)

        op.execute("""
            CREATE TRIGGER trg_prevent_leader_demotion
            BEFORE UPDATE OF is_leader ON collaboration_members
            FOR EACH ROW
            EXECUTE FUNCTION prevent_team_leader_removal();
        """)


def downgrade() -> None:
    """Remove BugSense database schema."""

    dialect = op.get_bind().dialect.name

    # =========================================================
    # 1. REMOVE LEADER PROTECTION TRIGGERS
    # =========================================================

    if dialect == "sqlite":

        op.execute("DROP TRIGGER IF EXISTS trg_prevent_leader_delete")
        op.execute("DROP TRIGGER IF EXISTS trg_prevent_leader_demotion")

    elif dialect == "postgresql":

        op.execute("""
            DROP TRIGGER IF EXISTS trg_prevent_leader_delete
            ON collaboration_members
        """)

        op.execute("""
            DROP TRIGGER IF EXISTS trg_prevent_leader_demotion
            ON collaboration_members
        """)

        op.execute("""
            DROP FUNCTION IF EXISTS prevent_team_leader_removal()
        """)

    # =========================================================
    # 2. DROP TABLES IN REVERSE DEPENDENCY ORDER
    # =========================================================

    op.drop_table("duplicate_matches")
    op.drop_table("duplicate_detection_runs")
    op.drop_table("project_members")
    op.drop_table("project_invitations")
    op.drop_table("bug_reports")
    op.drop_table("user_sessions")
    op.drop_table("projects")
    op.drop_table("otp_verifications")
    op.drop_table("notifications")
    op.drop_table("collaboration_members")
    op.drop_table("collaboration_accounts")
    op.drop_table("users")
    op.drop_table("project_categories")
