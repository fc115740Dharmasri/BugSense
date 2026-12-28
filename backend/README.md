# BugSense Backend (FastAPI)

## Run (from the repository root, Python 3.12+)
```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt -r backend/requirements.txt
python -m src.nlp.vectorizer --project firefox
python -m src.nlp.vectorizer --project vscode
copy backend\.env.example backend\.env
uvicorn backend.main:app --reload
```
- Interactive API docs (try every endpoint): http://localhost:8000/docs
- Tests: `python -m pytest backend/tests`
- Database: until the Database Engineer's database is ready, a temporary SQLite file is created
  automatically. To switch, set `DATABASE_URL` and `AUTO_CREATE_TABLES=false` in `backend/.env`.

## Files
| File | What it does |
|---|---|
| `main.py` | App, CORS, error format |
| `models.py`, `database.py` | Backend's mapping and connection to the database (see `DATABASE_CONTRACT.md`) |
| `routers/auth.py`, `profile.py` | Register, login, logout, password reset, profile, picture |
| `routers/projects.py` | Projects, members, 24h single-use invitations |
| `routers/bugs.py` | Submit, view, edit, search, filters |
| `routers/dashboard.py` | Dashboard summary |
| `nlp_service.py` | Connects the existing NLP module (`src/` unchanged) |
| `deps.py`, `security.py` | Permissions, hashing, tokens |

## For the Frontend Developer
Send `Authorization: Bearer <access_token>` on everything except register, login,
forgot/reset password and invitation preview. Errors: `{"message": "...", "errors": {field: msg}}`.
Dates are UTC (`...Z`).

| Method | Endpoint | Body / query |
|---|---|---|
| POST | /api/auth/register | username, full_name, email, password, confirm_password |
| POST | /api/auth/login | username, password |
| POST | /api/auth/logout | |
| GET | /api/auth/me | |
| POST | /api/auth/forgot-password | email |
| POST | /api/auth/reset-password | token, password, confirm_password |
| GET, PUT | /api/profile | full_name, email + current_password, role, about_me |
| POST | /api/profile/picture | multipart field `file` (PNG/JPEG/WEBP, max 2 MB) |
| GET | /api/dashboard | |
| GET, POST | /api/projects | project_name, category (`Firefox` / `VS Code`), description |
| GET, PATCH | /api/projects/{id} | project_name, description |
| GET | /api/projects/{id}/members | |
| DELETE | /api/projects/{id}/members/{userId} | owner only |
| GET, POST | /api/projects/{id}/invitations | email (owner only) |
| DELETE | /api/projects/{id}/invitations/{invitationId} | owner only |
| GET | /api/invitations/preview?token= | public |
| POST | /api/invitations/accept | token |
| GET | /api/projects/{id}/bugs, /api/bugs | from_date, to_date, project_name, category, status, search, page, page_size, tz_offset_minutes (/api/bugs also project_id) |
| POST | /api/bugs | project_id, summary, description |
| GET, PUT | /api/bugs/{id} | project_id, summary, description |
| POST | /api/bugs/{id}/recheck | retry a `Pending` report |

Frontend pages needed for emailed links: `/invite?token=` and `/reset-password?token=`.

## Rules chosen here (confirm with the team)
- Status: `Duplicate` = a match reached the threshold; `New` = checked, no strong match;
  `Pending` = the check could not run. The report is saved either way.
- Edit a report: its submitter or the project owner. Moving it also needs membership of the destination.
- Only the owner invites/removes members. The owner cannot be removed.
- A new report is compared with earlier reports of its project. An edited report is compared
  with all other reports of its project, and reports that listed it are re-checked.
- Reports that did not list the edited report before are not re-checked.
- Email verification is not implemented (optional in the requirements).
- Historical CSV data is used only to fit the vectorizers, never as project reports.

## Limits
Run **one** server worker (the duplicate detector cache and login rate limit are in memory).
The temporary database is not migrated: after changing `models.py`, delete `backend/bugsense.db`.
