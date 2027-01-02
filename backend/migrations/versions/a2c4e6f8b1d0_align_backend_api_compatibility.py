"""Align database schema with Backend PR #15 API requirements (non-destructive).

Revision ID: a2c4e6f8b1d0
Revises: f1d268b3861d
Create Date: 2027-01-02 09:00:00.000000

Changes:
- Create password_reset_tokens and shared_login_challenges tables.
- Add nullable projects.description and bug_reports.submitted_by_name columns.
- Widen users.role and collaboration_members.role to VARCHAR(80).
- Update CHECK constraints on otp_verifications.purpose (5 active + 2 legacy),
  project_invitations.status (adds 'cancelled'), and duplicate_matches.similarity_percent (0..100).
- Preserve all SQLite expression indexes and team-leader protection triggers across batch alters.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a2c4e6f8b1d0"
down_revision: Union[str, Sequence[str], None] = "f1d268b3861d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ID_TYPE = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def _restore_sqlite_indexes_and_triggers() -> None:
    """SQLite batch_alter_table rebuilds altered tables, dropping unreflected
    expression-based indexes and table triggers. Recreate them idempotently.
    """
    if op.get_bind().dialect.name != "sqlite":
        return

    # Expression-based indexes from initial schema (f1d268b3861d)
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_users_username_lower "
        "ON users (lower(username))"
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email_lower "
        "ON users (lower(email))"
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_collab_member_email_lower "
        "ON collaboration_members (collaboration_id, lower(email)) "
        "WHERE email IS NOT NULL"
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_collab_one_leader "
        "ON collaboration_members (collaboration_id) "
        "WHERE is_leader = 1"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_otp_lookup "
        "ON otp_verifications (lower(email), purpose, created_at)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_invitations_project_email_status "
        "ON project_invitations (project_id, lower(email), status)"
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_single_project_name_lower "
        "ON projects (owner_user_id, lower(name)) "
        "WHERE collaboration_id IS NULL"
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_collab_project_name_lower "
        "ON projects (collaboration_id, lower(name)) "
        "WHERE collaboration_id IS NOT NULL"
    )

    # Team leader protection triggers on collaboration_members
    op.execute("DROP TRIGGER IF EXISTS trg_prevent_leader_delete")
    op.execute("DROP TRIGGER IF EXISTS trg_prevent_leader_demotion")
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
    op.execute("""
        CREATE TRIGGER trg_prevent_leader_demotion
        BEFORE UPDATE OF is_leader ON collaboration_members
        FOR EACH ROW
        WHEN OLD.is_leader = 1 AND NEW.is_leader = 0
        BEGIN
            SELECT RAISE(ABORT, 'Team leader cannot be demoted.');
        END;
    """)


def upgrade() -> None:
    # 1. Create missing security/authentication tables required by backend routers
    op.create_table(
        "password_reset_tokens",
        sa.Column("token_hash", sa.String(length=64), primary_key=True),
        sa.Column(
            "user_id",
            ID_TYPE,
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_password_reset_tokens_user_id", "password_reset_tokens", ["user_id"])

    op.create_table(
        "shared_login_challenges",
        sa.Column("token_hash", sa.String(length=64), primary_key=True),
        sa.Column(
            "collaboration_id",
            ID_TYPE,
            sa.ForeignKey("collaboration_accounts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_index(
        "ix_shared_login_challenges_collaboration_id",
        "shared_login_challenges",
        ["collaboration_id"],
    )

    # 2. Add nullable backend columns directly (non-destructive on SQLite & PostgreSQL)
    op.add_column("projects", sa.Column("description", sa.Text(), nullable=True))
    op.add_column("bug_reports", sa.Column("submitted_by_name", sa.String(length=150), nullable=True))

    # 3. Widen role lengths cleanly to match Pydantic schema max_length=80
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column(
            "role",
            existing_type=sa.String(length=50),
            type_=sa.String(length=80),
            existing_nullable=False,
            existing_server_default="Developer",
        )

    with op.batch_alter_table("collaboration_members") as batch_op:
        batch_op.alter_column(
            "role",
            existing_type=sa.String(length=50),
            type_=sa.String(length=80),
            existing_nullable=False,
            existing_server_default="Member",
        )

    # 4. Update CHECK constraints non-destructively (batch_alter_table preserves existing rows)
    with op.batch_alter_table("otp_verifications") as batch_op:
        batch_op.drop_constraint("ck_otp_purpose", type_="check")
        batch_op.create_check_constraint(
            "ck_otp_purpose",
            "purpose IN ("
            "'single_register', 'collab_leader_register', 'shared_login', "
            "'member_email_verify', 'password_reset', "
            "'registration', 'collaboration_invitation'"
            ")",
        )

    with op.batch_alter_table("project_invitations") as batch_op:
        batch_op.drop_constraint("ck_project_invitation_status", type_="check")
        batch_op.create_check_constraint(
            "ck_project_invitation_status",
            "status IN ('pending', 'accepted', 'cancelled', 'revoked', 'expired')",
        )

    with op.batch_alter_table("duplicate_matches") as batch_op:
        batch_op.drop_constraint("ck_match_percent", type_="check")
        batch_op.create_check_constraint(
            "ck_match_percent",
            "similarity_percent BETWEEN 0 AND 100",
        )

    _restore_sqlite_indexes_and_triggers()


def downgrade() -> None:
    with op.batch_alter_table("duplicate_matches") as batch_op:
        batch_op.drop_constraint("ck_match_percent", type_="check")
        batch_op.create_check_constraint(
            "ck_match_percent",
            "similarity_percent BETWEEN 1 AND 100",
        )

    with op.batch_alter_table("project_invitations") as batch_op:
        batch_op.drop_constraint("ck_project_invitation_status", type_="check")
        batch_op.create_check_constraint(
            "ck_project_invitation_status",
            "status IN ('pending', 'accepted', 'revoked', 'expired')",
        )

    with op.batch_alter_table("otp_verifications") as batch_op:
        batch_op.drop_constraint("ck_otp_purpose", type_="check")
        batch_op.create_check_constraint(
            "ck_otp_purpose",
            "purpose IN ('registration', 'password_reset', 'collaboration_invitation')",
        )

    with op.batch_alter_table("collaboration_members") as batch_op:
        batch_op.alter_column(
            "role",
            existing_type=sa.String(length=80),
            type_=sa.String(length=50),
            existing_nullable=False,
            existing_server_default="Member",
        )

    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column(
            "role",
            existing_type=sa.String(length=80),
            type_=sa.String(length=50),
            existing_nullable=False,
            existing_server_default="Developer",
        )

    with op.batch_alter_table("bug_reports") as batch_op:
        batch_op.drop_column("submitted_by_name")

    with op.batch_alter_table("projects") as batch_op:
        batch_op.drop_column("description")

    op.drop_index("ix_shared_login_challenges_collaboration_id", table_name="shared_login_challenges")
    op.drop_table("shared_login_challenges")

    op.drop_index("ix_password_reset_tokens_user_id", table_name="password_reset_tokens")
    op.drop_table("password_reset_tokens")

    _restore_sqlite_indexes_and_triggers()
