"""End-to-end API tests.   python -m pytest backend/tests"""
import os
import re
import tempfile
from datetime import timedelta

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["UPLOAD_DIR"] = f"{_tmp}/uploads"
os.environ["SMTP_HOST"] = ""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from backend import emailer, nlp_service
from backend.database import Base, SessionLocal, engine
from backend.main import app
from backend.models import ProjectInvitation, utcnow
from src.detection import DuplicateDetector
from src.nlp.vectorizer import ProjectVectorizerBundle, create_tfidf_vectorizer

CRASH = {"summary": "Editor crashes when saving file",
         "description": "The editor crashes every time I save a large file."}
THEME = {"summary": "Dark theme colours wrong", "description": "Sidebar text is invisible in dark theme."}

outbox = []


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    corpus = [" ".join(r.values()).lower().replace(".", "") for r in (CRASH, THEME)]
    bundles = {name: ProjectVectorizerBundle(name, create_tfidf_vectorizer(2).fit(corpus))
               for name in ("firefox", "vscode")}
    nlp_service.set_detector(DuplicateDetector(vectorizers=bundles))
    outbox.clear()
    monkeypatch.setattr(emailer, "send_email", lambda to, subject, body: outbox.append((to, body)))


client = TestClient(app)


def signup(name):
    body = {"username": name, "full_name": name.title(), "email": f"{name}@example.com",
            "password": "password123", "confirm_password": "password123"}
    assert client.post("/api/auth/register", json=body).status_code == 201
    token = client.post("/api/auth/login", json={"username": name, "password": "password123"}).json()
    return {"Authorization": f"Bearer {token['access_token']}"}


def make_project(headers, name="Project 1", category="Firefox"):
    return client.post("/api/projects", headers=headers,
                       json={"project_name": name, "category": category}).json()["project_id"]


def submit(headers, project_id, report=CRASH):
    response = client.post("/api/bugs", headers=headers, json={"project_id": project_id, **report})
    assert response.status_code == 201, response.text
    return response.json()


def invite(owner, project_id, email):
    response = client.post(f"/api/projects/{project_id}/invitations", headers=owner, json={"email": email})
    assert response.status_code == 201, response.text
    return re.search(r"token=([\w-]+)", outbox[-1][1]).group(1)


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


def test_invitation_membership_and_removal():
    owner, bob, eve = signup("owner"), signup("bob"), signup("eve")
    project_id = make_project(owner)
    token = invite(owner, project_id, "bob@example.com")
    accept = lambda who: client.post("/api/invitations/accept", headers=who, json={"token": token})
    assert accept(eve).status_code == 403          # wrong email
    assert accept(bob).status_code == 200
    assert accept(bob).status_code == 410          # single use
    assert client.post(f"/api/projects/{project_id}/invitations", headers=bob,
                       json={"email": "eve@example.com"}).status_code == 403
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
    one, two = make_project(owner), make_project(owner)   # same name, same category
    first = submit(owner, one)
    assert first["status"] == "New" and first["detection"]["matches"] == []
    other = submit(owner, two)                            # identical text, other project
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

    client.put(url, headers=owner, json=THEME)            # text changed
    assert get_second()["status"] == "New"
    client.put(url, headers=owner, json=CRASH)
    client.put(f"/api/bugs/{second['bug_id']}", headers=owner, json={"description": CRASH["description"] + " !"})
    assert get_second()["status"] == "Duplicate"

    moved = client.put(url, headers=owner, json={"project_id": two}).json()
    assert moved["project_id"] == two and moved["detection"]["matches"] == []
    assert moved["submitted_at"] == first["submitted_at"]
    assert get_second()["detection"]["matches"] == []


def test_filters_and_outsiders():
    owner, eve = signup("owner"), signup("eve")
    project_id = make_project(owner)
    bug = submit(owner, project_id)
    submit(owner, project_id, THEME)
    url = f"/api/projects/{project_id}/bugs"
    assert client.get(url, headers=owner, params={"search": "crash", "status": "New"}).json()["total"] == 1
    assert client.get(url, headers=owner, params={"search": bug["report_id"]}).json()["total"] == 1
    assert client.get(url, headers=owner, params={"category": "VS Code"}).json()["total"] == 0
    assert client.get(url, headers=eve).status_code == 404
    assert client.get("/api/bugs", headers=eve).json()["total"] == 0


def test_picture_upload_checks_content():
    headers = signup("alice")
    upload = lambda data: client.post("/api/profile/picture", headers=headers,
                                      files={"file": ("a.png", data, "image/png")})
    assert upload(b"<script>").status_code == 415
    assert upload(b"\x89PNG\r\n\x1a\n" + b"0" * 10).status_code == 200
