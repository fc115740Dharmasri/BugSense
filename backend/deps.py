"""Shared dependencies: unified auth context (Single User, Collaboration Leader,
and Collaboration Shared Member) plus project & collaboration RBAC guards.
"""
from dataclasses import dataclass

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import (CollaborationAccount, CollaborationMember, Project,
                            ProjectMember, User, UserSession, utcnow)
from backend.security import hash_token

_bearer = HTTPBearer(auto_error=False)


@dataclass
class AuthContext:
    session: UserSession
    user: User | None
    collaboration: CollaborationAccount | None
    account_type: str               # "single" | "collaboration"
    is_team_leader: bool
    active_member_email: str | None
    active_member_name: str | None

    @property
    def actor_user_id(self) -> int:
        if self.user is not None:
            return self.user.id
        if self.collaboration is not None:
            return self.collaboration.leader_user_id
        raise HTTPException(401, "Invalid session.")

    @property
    def display_name(self) -> str:
        if self.collaboration is not None:
            return self.collaboration.team_name or "Collaboration Team"
        if self.user is not None:
            return self.user.full_name
        return "User"


def get_token(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> str:
    if credentials is None:
        raise HTTPException(401, "Please log in.")
    return credentials.credentials


def get_auth_context(
    token: str = Depends(get_token),
    db: Session = Depends(get_db),
) -> AuthContext:
    session = db.scalar(
        select(UserSession).where(
            UserSession.token_jti == hash_token(token),
            UserSession.revoked_at.is_(None),
        )
    )
    if session is None or session.expires_at < utcnow():
        raise HTTPException(401, "Your session has expired. Please log in again.")

    if session.collaboration_id is not None:
        collab = db.get(CollaborationAccount, session.collaboration_id)
        if collab is None:
            raise HTTPException(401, "Your session has expired. Please log in again.")
        leader = db.get(User, collab.leader_user_id)
        member_name = leader.full_name if (session.is_team_leader and leader) else None
        if not session.is_team_leader:
            member = db.scalar(
                select(CollaborationMember).where(
                    CollaborationMember.collaboration_id == collab.id,
                    func.lower(CollaborationMember.email) == (session.active_member_email or "").lower(),
                )
            )
            if member is None or not member.email_verified:
                raise HTTPException(401, "Your team member access has been revoked.")
            member_name = member.name
        return AuthContext(
            session=session,
            user=leader if session.is_team_leader else None,
            collaboration=collab,
            account_type="collaboration",
            is_team_leader=bool(session.is_team_leader),
            active_member_email=session.active_member_email,
            active_member_name=member_name,
        )

    user = db.get(User, session.user_id) if session.user_id is not None else None
    if user is None:
        raise HTTPException(401, "Your session has expired. Please log in again.")
    return AuthContext(
        session=session,
        user=user,
        collaboration=None,
        account_type="single",
        is_team_leader=False,
        active_member_email=user.email,
        active_member_name=user.full_name,
    )


def current_user(ctx: AuthContext = Depends(get_auth_context)) -> User:
    if ctx.user is None:
        raise HTTPException(403, "This endpoint is only available for individual user accounts.")
    return ctx.user


def require_collab(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
    if ctx.collaboration is None:
        raise HTTPException(403, "This endpoint requires a Collaboration Account session.")
    return ctx


def require_collab_leader(ctx: AuthContext = Depends(require_collab)) -> AuthContext:
    if not ctx.is_team_leader:
        raise HTTPException(403, "Only the Team Leader can perform this action.")
    return ctx


def visible_project_ids_stmt(ctx: AuthContext):
    """Subquery selecting project_ids accessible in the current workspace."""
    if ctx.collaboration is not None:
        return select(Project.id).where(
            Project.collaboration_id == ctx.collaboration.id
        )
    return (
        select(ProjectMember.project_id)
        .join(Project, Project.id == ProjectMember.project_id)
        .where(
            ProjectMember.user_id == ctx.actor_user_id,
            Project.collaboration_id.is_(None),
        )
    )


def require_member(db: Session, project_id: int, ctx: AuthContext) -> tuple[Project, str]:
    """404 (not 403) for outsiders, so project IDs cannot be probed. Returns (Project, role)."""
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(404, "Project not found.")
    if ctx.collaboration is not None:
        if project.collaboration_id != ctx.collaboration.id:
            raise HTTPException(404, "Project not found.")
        return project, ("Owner" if ctx.is_team_leader else "Member")
    membership = db.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == ctx.actor_user_id,
        )
    )
    if membership is None or project.collaboration_id is not None:
        raise HTTPException(404, "Project not found.")
    return project, membership.role


def require_owner(db: Session, project_id: int, ctx: AuthContext) -> Project:
    project, role = require_member(db, project_id, ctx)
    if role != "Owner":
        raise HTTPException(403, "Only the project owner can do this.")
    return project
