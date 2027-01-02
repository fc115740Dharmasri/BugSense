# BugSense – Database Development Report

## 1. Introduction

This report describes the database development work completed for the BugSense project. It covers database design, implementation, migrations, integrity constraints, maintenance, backup mechanisms, and testing.

## 2. Database Overview

The BugSense database contains 13 application tables:

1. users
2. user_sessions
3. otp_verifications
4. collaboration_accounts
5. collaboration_members
6. project_categories
7. projects
8. project_members
9. project_invitations
10. bug_reports
11. duplicate_detection_runs
12. duplicate_matches
13. notifications

The database uses SQLite for the current development environment.

## 3. Database Design

The database schema includes:

- Primary keys and foreign keys.
- Unique and check constraints.
- Relationships between users, teams, projects, and bug reports.
- Indexes for database operations.
- Triggers for team leader protection and constraints for self-match prevention.

The Entity Relationship Diagram is available at:

`docs/BugSense_ERD.png`

The Mermaid ERD source is available at:

`docs/database_erd.md`

## 4. SQLAlchemy Models

SQLAlchemy models are implemented across four modules:

- `backend/models/identity.py`
- `backend/models/collaboration.py`
- `backend/models/projects.py`
- `backend/models/reports.py`

All 13 application tables were compared against the SQLAlchemy model definitions. The column comparison passed.

## 5. Database Migrations

Alembic is used for database schema migrations.

Migration file:

`backend/migrations/versions/f1d268b3861d_create_initial_database_schema.py`

The following SQLite migration checks were completed successfully:

- Migration upgrade: PASSED
- Migration downgrade: PASSED
- Clean database migration build: PASSED
- Database integrity check: PASSED
- Foreign key violations: 0

PostgreSQL migration testing was not performed because a PostgreSQL service was unavailable in the development environment.

## 6. Seed Data

Seven project category records were verified.

Seed data verification:

- Category count: 7
- Total historical report count: 1,374,978
- Chromium relationship type: `predicted_unverified`

Result: PASSED.

## 7. Database Integrity and Functional Testing

The following functional checks were completed using temporary test databases:

- Foreign key constraints and cascade delete behaviour.
- Team leader deletion protection.
- Team leader demotion protection.
- Prevention of self-matching bug reports.
- Storage and retrieval of a 70,000-character Unicode description.
- Seed data integrity.
- Expired OTP and session cleanup behaviour.

All listed functional checks passed.

The main SQLite database was also verified:

- Integrity check: `ok`
- Foreign key violations: 0
- Application tables: 13

## 8. Database Maintenance

The maintenance module is:

`backend/maintenance.py`

It provides cleanup operations for:

- Expired OTP verification records older than the configured 24-hour grace period.
- Expired user sessions.

A Windows Task Scheduler task named `BugSense Database Cleanup` is configured to run daily at 2:10 AM.

## 9. Database Backup and Security

The backup module is:

`backend/backup.py`

Implemented features:

- SQLite database backup using SQLite's backup API.
- Fernet encryption using the Python cryptography package.
- Encrypted backup files with the `.enc` extension.
- Automatic deletion of backups older than 14 days.

The encryption key is stored separately from the project directory under the Windows user profile:

`%APPDATA%\BugSense\backup.key`

A Windows Task Scheduler task named `BugSense Database Backup` is configured to run daily at 2:00 AM.

Backup verification results:

- Encrypted backup creation: PASSED
- Decryption: PASSED
- Restored in-memory database integrity: `ok`
- Tables in backup: 14, including the Alembic version table
- Foreign key violations: 0

The encryption key must be securely retained. Losing the key will make the encrypted backups unrecoverable.

## 10. Automated Test Results

Automated tests are located in:

`tests/test_database.py`

Latest test execution:

`python -m pytest -v`

Results:

- 4 tests passed.
- Database integrity test: PASSED.
- Foreign key configuration test: PASSED.
- Foreign key violation test: PASSED.
- Application table existence test: PASSED.

Python compilation checks for the database, backup, and maintenance modules also passed.

## 11. Known Limitations

- PostgreSQL migration and runtime behaviour have not yet been verified.
- Actual execution of the scheduled tasks at their next scheduled times has not yet been observed.
- The backup encryption key requires a secure separate copy for disaster recovery.

## 12. Conclusion

The BugSense database implementation, SQLite migration workflow, integrity checks, functional verification, automated maintenance, and encrypted backup mechanism have been implemented and tested in the local development environment.

PostgreSQL compatibility and actual scheduled task execution remain to be verified.
