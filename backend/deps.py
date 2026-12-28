"""Shared dependencies: current user and project permission checks."""
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Project, ProjectMember, User, UserSession, utcnow
from backend.security import hash_token

_bearer = HTTPBearer(auto_error=False)


def get_token(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> str:
    if credentials is None:
        raise HTTPException(401, "Please log in.")
    return credentials.credentials


def current_user(token: str = Depends(get_token), db: Session = Depends(get_db)) -> User:
    session = db.get(UserSession, hash_token(token))
    if session is None or session.expires_at < utcnow():
        raise HTTPException(401, "Your session has expired. Please log in again.")
    return db.get(User, session.user_id)


def require_member(db: Session, project_id: int, user: User) -> tuple[Project, ProjectMember]:
    """404 (not 403) for outsiders, so project IDs cannot be probed."""
    membership = db.scalar(select(ProjectMember).where(
        ProjectMember.project_id == project_id, ProjectMember.user_id == user.user_id))
    if membership is None:
        raise HTTPException(404, "Project not found.")
    return db.get(Project, project_id), membership


def require_owner(db: Session, project_id: int, user: User) -> Project:
    project, membership = require_member(db, project_id, user)
    if membership.project_role != "Owner":
        raise HTTPException(403, "Only the project owner can do this.")
    return project
