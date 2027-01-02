"""Projects, members and email invitations (supports Single User and Collaboration workspaces)."""
import logging
import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend import config, emailer, security
from backend.database import get_db
from backend.deps import (AuthContext, current_user, get_auth_context,
                          require_member, require_owner,
                          visible_project_ids_stmt)
from backend.models import (Notification, Project, ProjectInvitation,
                            ProjectMember, User, utcnow)
from backend.schemas import InviteIn, ProjectIn, ProjectUpdateIn, TokenIn
from backend.serializers import iso, project_code, project_json
from src.nlp.vectorizer import normalize_project_name

router = APIRouter(prefix="/api", tags=["projects"])
log = logging.getLogger("bugsense.projects")
invite_preview_limiter = security.RateLimiter(limit=30, window_seconds=15 * 60)


@router.get("/projects")
def list_projects(
    category: str | None = None,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Project)
        .where(Project.id.in_(visible_project_ids_stmt(ctx)))
        .order_by(Project.id)
    )
    if category:
        try:
            cat_key = normalize_project_name(category)
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        stmt = stmt.where(Project.category_key == cat_key)
    projects = db.scalars(stmt).all()
    return [project_json(db, p, ctx) for p in projects]


@router.post("/projects", status_code=201)
def create_project(
    data: ProjectIn,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    collab_id = ctx.collaboration.id if ctx.collaboration is not None else None
    cat_key = normalize_project_name(data.category)
    now = utcnow()
    project = Project(
        project_code=f"TMP-{secrets.token_hex(6)}",
        name=data.project_name,
        category_key=cat_key,
        description=data.description,
        owner_user_id=ctx.actor_user_id,
        collaboration_id=collab_id,
        created_at=now,
        updated_at=now,
    )
    db.add(project)
    try:
        db.flush()
        project.project_code = project_code(project.id)
        db.add(
            ProjectMember(
                project_id=project.id,
                user_id=ctx.actor_user_id,
                role="Owner",
                joined_at=now,
            )
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A project with this name already exists.")
    db.refresh(project)
    return project_json(db, project, ctx)


@router.get("/projects/{project_id}")
def get_project(
    project_id: int,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    project, _ = require_member(db, project_id, ctx)
    return {**project_json(db, project, ctx), "members": _members(db, project_id)}


@router.patch("/projects/{project_id}")
def update_project(
    project_id: int,
    data: ProjectUpdateIn,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    # category cannot change: it decides which TF-IDF vectorizer the project uses
    project = require_owner(db, project_id, ctx)
    changes = data.model_dump(exclude_unset=True)
    if changes.get("project_name"):
        project.name = changes["project_name"]
    if "description" in changes:
        project.description = changes["description"]
    project.updated_at = utcnow()
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A project with this name already exists.")
    return project_json(db, project, ctx)


@router.delete("/projects/{project_id}")
def delete_project(
    project_id: int,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    project = require_owner(db, project_id, ctx)
    db.delete(project)
    db.commit()
    return {"message": "Project deleted."}


def _members(db: Session, project_id: int) -> list:
    members = db.scalars(
        select(ProjectMember)
        .where(ProjectMember.project_id == project_id)
        .order_by(ProjectMember.id)
    ).all()
    return [
        {
            "user_id": m.user_id,
            "full_name": m.user.full_name,
            "username": m.user.username,
            "email": m.user.email,
            "project_role": m.role,
            "joined_at": iso(m.joined_at),
        }
        for m in members
    ]


@router.get("/projects/{project_id}/members")
def list_members(
    project_id: int,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    require_member(db, project_id, ctx)
    return _members(db, project_id)


@router.delete("/projects/{project_id}/members/{user_id}")
def remove_member(
    project_id: int,
    user_id: int,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    project = require_owner(db, project_id, ctx)
    if user_id == project.owner_user_id:
        raise HTTPException(403, "The project owner cannot be removed.")
    membership = db.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
    )
    if membership is None:
        raise HTTPException(404, "Member not found.")
    db.delete(membership)
    db.commit()
    return {"message": "Member removed."}


# ---------- invitations ----------

@router.post("/projects/{project_id}/invitations", status_code=201)
def invite(
    project_id: int,
    data: InviteIn,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    project = require_owner(db, project_id, ctx)
    inviter = db.get(User, ctx.actor_user_id)
    email = data.email.lower()
    if db.scalar(
        select(ProjectMember)
        .join(User, User.id == ProjectMember.user_id)
        .where(ProjectMember.project_id == project_id, func.lower(User.email) == email)
    ):
        raise HTTPException(409, "This person is already a project member.")

    now = utcnow()
    pending = db.scalar(
        select(ProjectInvitation).where(
            ProjectInvitation.project_id == project_id,
            func.lower(ProjectInvitation.email) == email,
            ProjectInvitation.status == "pending",
        )
    )
    if pending:
        if pending.expires_at > now:
            raise HTTPException(
                409,
                "An invitation is already pending for this email. Cancel it first to send a new one.",
            )
        pending.status = "expired"
        db.flush()

    token = security.new_token()
    invitation = ProjectInvitation(
        project_id=project_id,
        email=email,
        invited_by_user_id=inviter.id,
        token_hash=security.hash_token(token),
        status="pending",
        expires_at=now + timedelta(hours=config.INVITATION_HOURS),
        created_at=now,
    )
    db.add(invitation)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An invitation is already pending for this email.")

    invited_user = db.scalar(select(User).where(func.lower(User.email) == email))
    if invited_user is not None:
        db.add(
            Notification(
                user_id=invited_user.id,
                type="project_invite",
                title=f"Invitation to {project.name}",
                body=f"{inviter.full_name} invited you to join {project.name} ({project.category_display}).",
                link_path=f"/projects/{project.id}/members",
                created_at=now,
            )
        )
        db.commit()

    try:
        emailer.send_email(
            email,
            f"{inviter.full_name} invited you to {project.name} on BugSense",
            f"You were invited to the {project.category_display} project '{project.name}'.\n\n"
            f"Accept within {config.INVITATION_HOURS} hours (the link works once):\n"
            f"{config.FRONTEND_URL}/invite?token={token}\n\n"
            f"Log in or register with this email address: {email}",
        )
    except Exception:
        log.exception("Invitation email failed")
        invitation.status = "cancelled"
        db.commit()
        raise HTTPException(502, "The invitation email could not be sent. Please try again.")
    payload = {
        "message": "Invitation sent.",
        "invitation_id": invitation.id,
        "expires_at": iso(invitation.expires_at),
    }
    if config.DEV_EXPOSE_OTP:
        payload["dev_invite_token"] = token
    return payload


@router.get("/projects/{project_id}/invitations")
def list_invitations(
    project_id: int,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    require_owner(db, project_id, ctx)
    now = utcnow()
    rows = db.scalars(
        select(ProjectInvitation)
        .where(ProjectInvitation.project_id == project_id)
        .order_by(ProjectInvitation.id.desc())
    ).all()
    return [
        {
            "invitation_id": i.id,
            "email": i.email,
            "status": "expired" if i.status == "pending" and i.expires_at < now else i.status,
            "expires_at": iso(i.expires_at),
        }
        for i in rows
    ]


@router.delete("/projects/{project_id}/invitations/{invitation_id}")
def cancel_invitation(
    project_id: int,
    invitation_id: int,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    require_owner(db, project_id, ctx)
    invitation = db.get(ProjectInvitation, invitation_id)
    if invitation is None or invitation.project_id != project_id or invitation.status != "pending":
        raise HTTPException(404, "Pending invitation not found.")
    invitation.status = "cancelled"
    db.commit()
    return {"message": "Invitation cancelled."}


def _usable_invitation(db: Session, token: str) -> ProjectInvitation:
    invitation = db.scalar(
        select(ProjectInvitation).where(
            ProjectInvitation.token_hash == security.hash_token(token)
        )
    )
    if invitation is None:
        raise HTTPException(404, "Invalid invitation link.")
    if invitation.status == "accepted":
        raise HTTPException(410, "This invitation has already been used.")
    if invitation.status != "pending" or invitation.expires_at <= utcnow():
        raise HTTPException(410, "This invitation has expired or was cancelled.")
    return invitation


@router.get("/invitations/preview")
def preview_invitation(token: str, request: Request, db: Session = Depends(get_db)):
    """Public: lets the frontend decide between the Login and Register pages."""
    invite_preview_limiter.hit(security.client_ip(request))
    invitation = _usable_invitation(db, token)
    return {
        "email": invitation.email,
        "project_name": invitation.project.name,
        "category": invitation.project.category_display,
        "invited_by": invitation.inviter.full_name,
        "account_exists": db.scalar(
            select(User.id).where(func.lower(User.email) == invitation.email.lower())
        )
        is not None,
        "expires_at": iso(invitation.expires_at),
    }


@router.post("/invitations/accept")
def accept_invitation(
    data: TokenIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    invitation = _usable_invitation(db, data.token)
    if invitation.email.lower() != user.email.lower():
        raise HTTPException(403, "This invitation was sent to a different email address.")
    now = utcnow()
    claimed = db.execute(
        update(ProjectInvitation)
        .where(
            ProjectInvitation.id == invitation.id,
            ProjectInvitation.status == "pending",
        )
        .values(status="accepted", accepted_at=now)
    )
    if claimed.rowcount != 1:
        raise HTTPException(410, "This invitation has already been used.")
    db.add(
        ProjectMember(
            project_id=invitation.project_id,
            user_id=user.id,
            role="Member",
            joined_at=now,
        )
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "You are already a member of this project.")
    return {"message": "You joined the project.", "project_id": invitation.project_id}
