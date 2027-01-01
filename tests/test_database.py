from sqlalchemy import inspect, text

from backend.database import engine


EXPECTED_TABLES = {
    "users",
    "user_sessions",
    "otp_verifications",
    "collaboration_accounts",
    "collaboration_members",
    "project_categories",
    "projects",
    "project_members",
    "project_invitations",
    "bug_reports",
    "duplicate_detection_runs",
    "duplicate_matches",
    "notifications",
}


def test_all_13_application_tables_exist():
    inspector = inspect(engine)
    actual_tables = set(inspector.get_table_names())

    assert EXPECTED_TABLES.issubset(actual_tables)


def test_database_integrity():
    with engine.connect() as connection:
        result = connection.execute(
            text("PRAGMA integrity_check")
        ).scalar()

    assert result == "ok"


def test_foreign_keys_are_enabled():
    with engine.connect() as connection:
        result = connection.execute(
            text("PRAGMA foreign_keys")
        ).scalar()

    assert result == 1


def test_no_foreign_key_violations():
    with engine.connect() as connection:
        result = connection.execute(
            text("PRAGMA foreign_key_check")
        ).fetchall()

    assert result == []
