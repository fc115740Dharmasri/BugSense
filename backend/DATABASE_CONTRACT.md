# What the backend expects from the database

For the Database Engineer. You design and build the database; this lists what the backend code reads and writes.
Names and types may differ, as long as the backend is told (only `models.py` changes). The relationships and unique rules must stay.

## users
| Column | Type | Rules |
|---|---|---|
| user_id | INTEGER | primary key, auto-generated |
| username | VARCHAR(30) | unique, required |
| full_name | VARCHAR(100) | required |
| email | VARCHAR(254) | unique, required |
| password_hash | VARCHAR(255) | required |
| created_at | DATETIME | required |

## password_reset_tokens
| Column | Type | Rules |
|---|---|---|
| token_hash | VARCHAR(64) | primary key |
| user_id | INTEGER | FK → users.user_id, required |
| expires_at | DATETIME | required |

## projects
| Column | Type | Rules |
|---|---|---|
| project_id | INTEGER | primary key, auto-generated |
| project_name | VARCHAR(100) | required |
| category | VARCHAR(20) | required |
| description | TEXT |  |
| owner_id | INTEGER | FK → users.user_id, required |
| created_at | DATETIME | required |

## user_profiles
| Column | Type | Rules |
|---|---|---|
| profile_id | INTEGER | primary key, auto-generated |
| user_id | INTEGER | FK → users.user_id, unique, required |
| profile_picture | VARCHAR(255) |  |
| role | VARCHAR(50) |  |
| about_me | TEXT |  |

## user_sessions
| Column | Type | Rules |
|---|---|---|
| token_hash | VARCHAR(64) | primary key |
| user_id | INTEGER | FK → users.user_id, required |
| expires_at | DATETIME | required |

## bug_reports
| Column | Type | Rules |
|---|---|---|
| bug_id | INTEGER | primary key, auto-generated |
| project_id | INTEGER | FK → projects.project_id, required |
| submitted_by | INTEGER | FK → users.user_id, required |
| summary | VARCHAR(255) | required |
| description | TEXT | required |
| submitted_at | DATETIME | required |
| updated_at | DATETIME | required |
| detection_status | VARCHAR(10) | required |

## project_invitations
| Column | Type | Rules |
|---|---|---|
| invitation_id | INTEGER | primary key, auto-generated |
| project_id | INTEGER | FK → projects.project_id, required |
| invited_email | VARCHAR(254) | required |
| invited_by | INTEGER | FK → users.user_id, required |
| invitation_token | VARCHAR(64) | unique, required |
| status | VARCHAR(10) | required |
| expires_at | DATETIME | required |
| created_at | DATETIME | required |

## project_members
| Column | Type | Rules |
|---|---|---|
| membership_id | INTEGER | primary key, auto-generated |
| project_id | INTEGER | FK → projects.project_id, required |
| user_id | INTEGER | FK → users.user_id, required |
| project_role | VARCHAR(10) | required |
| joined_at | DATETIME | required |

## duplicate_matches
| Column | Type | Rules |
|---|---|---|
| match_id | INTEGER | primary key, auto-generated |
| new_bug_id | INTEGER | FK → bug_reports.bug_id, required |
| matched_bug_id | INTEGER | FK → bug_reports.bug_id, required |
| similarity_score | FLOAT | required |
| is_possible_duplicate | BOOLEAN | required |
| created_at | DATETIME | required |

## Other rules
- `projects.category`: `Firefox` or `VS Code`.
- `project_members.project_role`: `Owner` or `Member`. Unique (`project_id`, `user_id`).
- `project_invitations.status`: `pending`, `accepted`, `cancelled`, `expired`. Only one `pending` row per (`project_id`, `invited_email`).
- `bug_reports.detection_status`: `New`, `Pending`, `Duplicate`. IDs must increase with submission order and never be reused.
- `duplicate_matches`: unique (`new_bug_id`, `matched_bug_id`), the two must differ, score 0 to 1.
- Token columns hold SHA-256 hashes, never the raw token.
- Default values (dates, statuses) are set by the backend.
