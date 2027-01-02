"""Comprehensive API tests covering Single User, 6-Digit Email OTP, Collaboration Teams,
7 NLP Categories, Projects, Members/Invitations, Bug Reports, Duplicate Pairs, Search,
Notifications, and Security Guards.   Run: python -m pytest -v backend/tests
"""
import os
import re
import tempfile
from datetime import timedelta

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["UPLOAD_DIR"] = f"{_tmp}/uploads"
os.environ["SMTP_HOST"] = ""
os.environ["OTP_RESEND_COOLDOWN_SECONDS"] = "0"
os.environ["DEV_EXPOSE_OTP"] = "false"
os.environ["REQUIRE_REGISTRATION_OTP"] = "true"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, event, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from backend import config as backend_config
from backend import emailer, main as backend_main, nlp_service, otp_service
from backend.database import Base, get_db
from backend.main import (_SQLITE_LEADER_DEMOTION_TRIGGER,
                          _SQLITE_LEADER_GUARD_TRIGGER, app)
from backend.models import CollaborationMember, ProjectInvitation, utcnow
from backend.routers import auth as auth_router
from backend.routers import categories as categories_router
from backend.routers import profile as profile_router
from backend.routers import projects as projects_router
from backend.security import RateLimiter
from src.detection import DuplicateDetector
from src.nlp.vectorizer import (SUPPORTED_PROJECTS, ProjectVectorizerBundle,
                                create_tfidf_vectorizer)

# Dedicated isolated test SQLite engine so running test_api.py in the same pytest
# session as tests/test_database.py can NEVER touch data/bugsense.db or any dev DB.
_test_db_url = f"sqlite:///{_tmp}/test.db"
engine = create_engine(
    _test_db_url,
    connect_args={"check_same_thread": False},
    pool_pre_ping=True,
)


@event.listens_for(engine, "connect")
def _enable_test_fk(dbapi_connection, _connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False,
)


def _override_get_db():
    with SessionLocal() as db:
        yield db

CRASH = {
    "summary": "Editor crashes when saving file",
    "description": "The editor crashes every time I save a large file.",
}
THEME = {
    "summary": "Dark theme colours wrong",
    "description": "Sidebar text is invisible in dark theme.",
}

outbox = []


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(backend_main, "SessionLocal", SessionLocal)
    monkeypatch.setattr(backend_config, "UPLOAD_DIR", __import__("pathlib").Path(_tmp) / "uploads")
    monkeypatch.setattr(backend_config, "SMTP_HOST", "")
    monkeypatch.setattr(backend_config, "OTP_RESEND_COOLDOWN_SECONDS", 0)
    monkeypatch.setattr(backend_config, "DEV_EXPOSE_OTP", False)
    monkeypatch.setattr(backend_config, "REQUIRE_REGISTRATION_OTP", True)
    app.dependency_overrides[get_db] = _override_get_db

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        conn.execute(text(_SQLITE_LEADER_GUARD_TRIGGER))
        conn.execute(text(_SQLITE_LEADER_DEMOTION_TRIGGER))
    with SessionLocal() as db:
        categories_router.seed_categories(db)
    corpus = [" ".join(r.values()).lower().replace(".", "") for r in (CRASH, THEME)]
    bundles = {
        name: ProjectVectorizerBundle(name, create_tfidf_vectorizer(2).fit(corpus))
        for name in SUPPORTED_PROJECTS
    }
    nlp_service.set_detector(DuplicateDetector(vectorizers=bundles))
    auth_router.login_limiter.hits.clear()
    auth_router.reset_limiter.hits.clear()
    auth_router.reset_ip_limiter.hits.clear()
    auth_router.otp_ip_limiter.hits.clear()
    auth_router.register_limiter.hits.clear()
    auth_router.shared_otp_limiter.hits.clear()
    profile_router.upload_limiter.hits.clear()
    projects_router.invite_preview_limiter.hits.clear()
    otp_service.otp_send_limiter.hits.clear()
    outbox.clear()
    monkeypatch.setattr(emailer, "send_email", lambda to, subject, body: outbox.append((to, body)))
    yield
    app.dependency_overrides.pop(get_db, None)


client = TestClient(app)


def extract_otp() -> str:
    match = re.search(r"code is:\s*(\d{6})", outbox[-1][1])
    assert match, f"No 6-digit OTP found in email: {outbox[-1][1]}"
    return match.group(1)


def signup(name):
    email = f"{name}@example.com"
    otp_res = client.post(
        "/api/auth/otp/send",
        json={"email": email, "purpose": "single_register", "username": name},
    )
    assert otp_res.status_code == 200, otp_res.text
    otp = extract_otp()
    body = {
        "username": name,
        "full_name": name.title(),
        "email": email,
        "password": "password123",
        "confirm_password": "password123",
        "otp": otp,
    }
    res = client.post("/api/auth/register", json=body)
    assert res.status_code == 201, res.text
    token = client.post("/api/auth/login", json={"username": name, "password": "password123"}).json()
    return {"Authorization": f"Bearer {token['access_token']}"}


def register_collab(
    team="Core QA Team",
    leader_user="sarah_lead",
    shared_user="core_qa_shared",
    leader_email="sarah@example.com",
):
    otp_res = client.post(
        "/api/auth/otp/send",
        json={
            "email": leader_email,
            "purpose": "collab_leader_register",
            "leader_username": leader_user,
            "shared_username": shared_user,
        },
    )
    assert otp_res.status_code == 200, otp_res.text
    otp = extract_otp()
    res = client.post(
        "/api/auth/register/collaboration",
        json={
            "team_name": team,
            "leader_name": "Sarah Jenkins",
            "leader_email": leader_email,
            "leader_username": leader_user,
            "leader_password": "leaderpass123",
            "confirm_leader_password": "leaderpass123",
            "shared_username": shared_user,
            "shared_password": "sharedpass123",
            "confirm_password": "sharedpass123",
            "otp": otp,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


def make_project(headers, name="Project 1", category="Firefox"):
    res = client.post(
        "/api/projects", headers=headers, json={"project_name": name, "category": category}
    )
    assert res.status_code == 201, res.text
    return res.json()["project_id"]


def submit(headers, project_id, report=CRASH):
    response = client.post("/api/bugs", headers=headers, json={"project_id": project_id, **report})
    assert response.status_code == 201, response.text
    return response.json()


def invite(owner, project_id, email):
    response = client.post(f"/api/projects/{project_id}/invitations", headers=owner, json={"email": email})
    assert response.status_code == 201, response.text
    return re.search(r"token=([\w-]+)", outbox[-1][1]).group(1)


def test_health_and_seven_categories():
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["categories_count"] == 7

    cats = client.get("/api/categories")
    assert cats.status_code == 200
    names = [c["name"] for c in cats.json()]
    assert names == [
        "Firefox",
        "VS Code",
        "Apache",
        "Eclipse",
        "KDE",
        "Chromium",
        "Firefox for Android",
    ]
    chromium = client.get("/api/categories/chromium").json()
    assert chromium["relationship_type"] == "predicted_unverified"
    assert chromium["predicted_pairs"] == 17783


def test_registration_otp_security_rules():
    # Missing OTP rejected
    bad = client.post(
        "/api/auth/register",
        json={
            "username": "nootp",
            "full_name": "No Otp",
            "email": "nootp@example.com",
            "password": "password123",
            "confirm_password": "password123",
        },
    )
    assert bad.status_code == 422

    # Wrong OTP rejected, valid OTP accepted once
    client.post("/api/auth/otp/send", json={"email": "otpuser@example.com", "purpose": "single_register"})
    real_otp = extract_otp()
    wrong = client.post(
        "/api/auth/register",
        json={
            "username": "otpuser",
            "full_name": "Otp User",
            "email": "otpuser@example.com",
            "password": "password123",
            "confirm_password": "password123",
            "otp": "000000" if real_otp != "000000" else "999999",
        },
    )
    assert wrong.status_code == 400
    ok = client.post(
        "/api/auth/register",
        json={
            "username": "otpuser",
            "full_name": "Otp User",
            "email": "otpuser@example.com",
            "password": "password123",
            "confirm_password": "password123",
            "otp": real_otp,
        },
    )
    assert ok.status_code == 201


def test_auth_and_logout():
    headers = signup("alice")
    assert client.get("/api/profile", headers=headers).status_code == 200
    bad = client.post("/api/auth/login", json={"username": "alice", "password": "wrong-password"})
    assert bad.status_code == 401
    client.post("/api/auth/logout", headers=headers)
    assert client.get("/api/profile", headers=headers).status_code == 401


def test_password_reset_is_single_use():
    headers = signup("alice")
    client.post("/api/auth/forgot-password", json={"email": "alice@example.com"})
    token = re.search(r"token=([\w-]+)", outbox[-1][1]).group(1)
    body = {"token": token, "password": "newpassword1", "confirm_password": "newpassword1"}
    assert client.post("/api/auth/reset-password", json=body).status_code == 200
    assert client.post("/api/auth/reset-password", json=body).status_code == 400
    assert client.get("/api/profile", headers=headers).status_code == 401


def test_collaboration_full_lifecycle_and_security():
    reg = register_collab()
    # Security: leaderUsername MUST NEVER appear in registration response
    assert "leaderUsername" not in reg["account"]
    assert "sarah_lead" not in str(reg)

    # Leader login directly with leader credentials
    lead_login = client.post(
        "/api/auth/login", json={"username": "sarah_lead", "password": "leaderpass123"}
    )
    assert lead_login.status_code == 200
    assert lead_login.json()["step"] == "authenticated"
    assert lead_login.json()["account"]["isTeamLeader"] is True
    assert "sarah_lead" not in str(lead_login.json())
    lead_headers = {"Authorization": f"Bearer {lead_login.json()['access_token']}"}

    # Edit team details (optional fields)
    upd = client.put(
        "/api/collaboration/profile",
        headers=lead_headers,
        json={"team_name": "Core QA Team", "team_title": "QA & Triage", "team_description": "Browser triage"},
    )
    assert upd.status_code == 200
    assert upd.json()["teamTitle"] == "QA & Triage"

    # Add member with custom free-text role (starts unverified)
    added = client.post(
        "/api/collaboration/members",
        headers=lead_headers,
        json={"name": "Daniel Brooks", "email": "daniel@example.com", "role": "Automation Lead"},
    )
    assert added.status_code == 201
    members = added.json()["members"]
    assert len(members) == 2
    leader_id = members[0]["id"]
    daniel_id = members[1]["id"]
    assert members[1]["role"] == "Automation Lead"
    assert members[1]["emailVerified"] is False

    # Leader CANNOT be removed via API OR DB trigger
    assert client.delete(f"/api/collaboration/members/{leader_id}", headers=lead_headers).status_code == 403
    with SessionLocal() as db:
        with pytest.raises(IntegrityError):
            db.execute(delete(CollaborationMember).where(CollaborationMember.id == leader_id))
            db.commit()
        db.rollback()

    # Shared login step 1: returns challenge_token, NOT access_token
    step1 = client.post(
        "/api/auth/login", json={"username": "core_qa_shared", "password": "sharedpass123"}
    )
    assert step1.status_code == 200
    assert step1.json()["step"] == "member_email"
    assert "access_token" not in step1.json()
    challenge = step1.json()["challenge_token"]

    # Shared login step 2: unknown email -> 403; unverified member email -> 403
    assert client.post(
        "/api/auth/login/shared/request-otp",
        json={"challenge_token": challenge, "member_email": "stranger@example.com"},
    ).status_code == 403
    assert client.post(
        "/api/auth/login/shared/request-otp",
        json={"challenge_token": challenge, "member_email": "daniel@example.com"},
    ).status_code == 403

    # Leader verifies Daniel's email -> now step 2 & step 3 succeed!
    ver = client.post(f"/api/collaboration/members/{daniel_id}/verify-email", headers=lead_headers)
    assert ver.status_code == 200
    assert ver.json()["members"][1]["emailVerified"] is True

    step2 = client.post(
        "/api/auth/login/shared/request-otp",
        json={"challenge_token": challenge, "member_email": "daniel@example.com"},
    )
    assert step2.status_code == 200
    shared_otp = extract_otp()

    step3 = client.post(
        "/api/auth/login/shared/verify-otp",
        json={"challenge_token": challenge, "member_email": "daniel@example.com", "otp": shared_otp},
    )
    assert step3.status_code == 200
    assert step3.json()["account"]["isTeamLeader"] is False
    assert step3.json()["account"]["activeMemberEmail"] == "daniel@example.com"
    member_headers = {"Authorization": f"Bearer {step3.json()['access_token']}"}

    # Shared member CANNOT edit team details or manage members (403)
    assert client.put(
        "/api/collaboration/profile", headers=member_headers, json={"team_name": "Hacked"}
    ).status_code == 403
    assert client.post(
        "/api/collaboration/members", headers=member_headers, json={"name": "Sneaky"}
    ).status_code == 403

    # Shared member CAN create projects & submit bugs in team workspace
    pid = make_project(member_headers, "Mobile QA", "Firefox for Android")
    bug = submit(member_headers, pid, CRASH)
    assert bug["submitted_by"]["email"] == "daniel@example.com"

    # Leader sees the project & bug in dashboard and results
    dash = client.get("/api/dashboard", headers=lead_headers).json()
    assert dash["total_projects"] == 1
    assert dash["total_bug_reports"] == 1
    assert dash["total_project_categories"] == 7

    # Leader removes Daniel -> Daniel's active session is immediately revoked (401)!
    rem = client.delete(f"/api/collaboration/members/{daniel_id}", headers=lead_headers)
    assert rem.status_code == 200
    assert client.get("/api/auth/me", headers=member_headers).status_code == 401


def test_summary_only_categories_and_duplicate_pairs():
    owner = signup("owner")
    apache_id = make_project(owner, "Apache Server", "Apache")
    first = submit(owner, apache_id, {"summary": "Editor crashes when saving file", "description": ""})
    assert first["status"] == "New"
    second = submit(owner, apache_id, {"summary": "Editor crashes when saving file", "description": ""})
    assert second["status"] == "Duplicate"
    assert second["duplicate_found"] is True
    assert len(second["duplicate_pairs"]) == 1

    # /api/results returns grouped Duplicate Pairs
    res = client.get("/api/results", headers=owner)
    assert res.status_code == 200
    payload = res.json()
    assert payload["duplicateFound"] is True
    assert payload["duplicatePairs"][0]["bugA"]["category"] == "Apache"
    assert payload["duplicatePairs"][0]["bugB"]["category"] == "Apache"

    # Notification was created for duplicate detection
    notifs = client.get("/api/notifications", headers=owner).json()
    assert notifs["unreadCount"] >= 1
    nid = notifs["items"][0]["id"]
    assert client.patch(f"/api/notifications/{nid}/read", headers=owner).json()["isRead"] is True


def test_invitation_membership_and_removal():
    owner, bob, eve = signup("owner"), signup("bob"), signup("eve")
    project_id = make_project(owner)
    token = invite(owner, project_id, "bob@example.com")
    accept = lambda who: client.post("/api/invitations/accept", headers=who, json={"token": token})
    assert accept(eve).status_code == 403
    assert accept(bob).status_code == 200
    assert accept(bob).status_code == 410
    assert client.post(
        f"/api/projects/{project_id}/invitations", headers=bob, json={"email": "eve@example.com"}
    ).status_code == 403
    bug = submit(bob, project_id)
    bob_id = bug["submitted_by"]["user_id"]
    client.delete(f"/api/projects/{project_id}/members/{bob_id}", headers=owner)
    assert client.get(f"/api/bugs/{bug['bug_id']}", headers=bob).status_code == 404
    assert client.get("/api/profile", headers=bob).status_code == 200


def test_expired_invitation():
    owner, bob = signup("owner"), signup("bob")
    token = invite(owner, make_project(owner), "bob@example.com")
    with SessionLocal() as db:
        db.execute(update(ProjectInvitation).values(expires_at=utcnow() - timedelta(seconds=1)))
        db.commit()
    assert client.post("/api/invitations/accept", headers=bob, json={"token": token}).status_code == 410


def test_duplicates_stay_inside_one_project():
    owner = signup("owner")
    one, two = make_project(owner, "Project 1"), make_project(owner, "Project 2")
    first = submit(owner, one)
    assert first["status"] == "New" and first["detection"]["matches"] == []
    other = submit(owner, two)
    assert other["status"] == "New" and other["detection"]["matches"] == []
    again = submit(owner, one)
    assert again["status"] == "Duplicate"
    assert [m["bug_id"] for m in again["detection"]["matches"]] == [first["bug_id"]]


def test_edit_and_move_refresh_results():
    owner = signup("owner")
    one, two = make_project(owner), make_project(owner, "Project 2")
    first, second = submit(owner, one), submit(owner, one)
    url = f"/api/bugs/{first['bug_id']}"
    get_second = lambda: client.get(f"/api/bugs/{second['bug_id']}", headers=owner).json()

    client.put(url, headers=owner, json=THEME)
    assert get_second()["status"] == "New"
    client.put(url, headers=owner, json=CRASH)
    client.put(f"/api/bugs/{second['bug_id']}", headers=owner, json={"description": CRASH["description"] + " !"})
    assert get_second()["status"] == "Duplicate"

    moved = client.put(url, headers=owner, json={"project_id": two}).json()
    assert moved["project_id"] == two and moved["detection"]["matches"] == []
    assert moved["submitted_at"] == first["submitted_at"]
    assert get_second()["detection"]["matches"] == []


def test_filters_project_name_search_and_outsiders():
    owner, eve = signup("owner"), signup("eve")
    project_id = make_project(owner, "Web Portal", "Chromium")
    bug = submit(owner, project_id)
    submit(owner, project_id, THEME)
    url = f"/api/projects/{project_id}/bugs"
    assert client.get(url, headers=owner, params={"search": "crash", "status": "New"}).json()["total"] == 1
    assert client.get(url, headers=owner, params={"search": "Web Portal"}).json()["total"] == 2
    assert client.get(url, headers=owner, params={"search": bug["report_id"]}).json()["total"] == 1
    assert client.get(url, headers=owner, params={"category": "VS Code"}).json()["total"] == 0
    assert client.get(url, headers=owner, params={"category": "Chromium"}).json()["total"] == 2
    assert client.get(url, headers=eve).status_code == 404
    assert client.get("/api/bugs", headers=eve).json()["total"] == 0

    # Topbar global search
    gs = client.get("/api/search", headers=owner, params={"q": "Web Portal"}).json()
    assert len(gs["projects"]) == 1
    assert len(gs["reports"]) == 2


def test_picture_upload_checks_content():
    headers = signup("alice")
    upload = lambda data: client.post(
        "/api/profile/picture", headers=headers, files={"file": ("a.png", data, "image/png")}
    )
    assert upload(b"<script>").status_code == 415
    ok = upload(b"\x89PNG\r\n\x1a\n" + b"0" * 10)
    assert ok.status_code == 200
    # Verify uploaded file is served with strict nosniff + sandbox CSP headers
    served = client.get(ok.json()["profile_picture_url"])
    assert served.status_code == 200
    assert served.headers.get("x-content-type-options") == "nosniff"
    assert "sandbox" in (served.headers.get("content-security-policy") or "")


def test_security_headers_and_cors_allowlist():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"
    assert res.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert "camera=()" in (res.headers.get("permissions-policy") or "")
    assert res.headers.get("cache-control") == "no-store"


def test_shared_login_no_username_oracle_and_rate_limiting():
    signup("single_u")
    register_collab()
    # Wrong password for single user, shared collab username, and unknown user MUST return identical error
    r1 = client.post("/api/auth/login", json={"username": "single_u", "password": "wrongpassword"})
    r2 = client.post("/api/auth/login", json={"username": "core_qa_shared", "password": "wrongpassword"})
    r3 = client.post("/api/auth/login", json={"username": "no_such_user", "password": "wrongpassword"})
    assert r1.status_code == r2.status_code == r3.status_code == 401
    assert r1.json()["message"] == r2.json()["message"] == r3.json()["message"] == "Invalid username or password."

    # Shared login email spray against a challenge token hits 429 rate limit
    step1 = client.post(
        "/api/auth/login", json={"username": "core_qa_shared", "password": "sharedpass123"}
    )
    challenge = step1.json()["challenge_token"]
    statuses = [
        client.post(
            "/api/auth/login/shared/request-otp",
            json={"challenge_token": challenge, "member_email": f"probe{i}@example.com"},
        ).status_code
        for i in range(11)
    ]
    assert statuses[-1] == 429


def test_otp_send_ip_rate_limit_prevents_enumeration():
    statuses = [
        client.post(
            "/api/auth/otp/send",
            json={"email": f"enum{i}@example.com", "purpose": "single_register", "username": f"u{i}"},
        ).status_code
        for i in range(21)
    ]
    assert statuses[-1] == 429


def test_crlf_input_rejection_and_upload_path_confinement(tmp_path):
    headers = signup("crlfuser")
    bad_proj = client.post(
        "/api/projects",
        headers=headers,
        json={"project_name": "Evil\r\nBcc: victim@example.com", "category": "Firefox"},
    )
    assert bad_proj.status_code == 422

    # Ensure _safe_unlink_upload cannot delete files outside UPLOAD_DIR via traversal strings
    outside = tmp_path / "protected.txt"
    outside.write_text("keep", encoding="utf-8")
    profile_router._safe_unlink_upload(f"../../{outside.name}")
    assert outside.exists()


def test_rate_limiter_bounded_key_eviction():
    rl = RateLimiter(limit=5, window_seconds=60, max_keys=5)
    for i in range(20):
        rl.hit(f"ip-{i}")
    assert len(rl.hits) <= 6
