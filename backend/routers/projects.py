"""Projects, members and email invitations (supports Single User and Collaboration workspaces)."""
import logging
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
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
from backend.serializers import iso, project_json

router = APIRouter(prefix="/api", tags=["projects"])
log = logging.getLogger("bugsense.projects")


@router.get("/projects")
def list_projects(
    category: str | None = None,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Project)
        .where(Project.project_id.in_(visible_project_ids_stmt(ctx)))
        .order_by(Project.project_id)
    )
    if category:
        stmt = stmt.where(Project.category == category)
    projects = db.scalars(stmt).all()
    return [project_json(db, p, ctx) for p in projects]


@router.post("/projects", status_code=201)
def create_project(
    data: ProjectIn,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
):
    collab_id = ctx.collaboration.collaboration_id if ctx.collaboration is not None else None
    project = Project(
        **data.model_dump(),
        owner_id=ctx.actor_user_id,
        collaboration_id=collab_id,
    )
    db.add(project)
    db.flush()
    db.add(
        ProjectMember(
            project_id=project.project_id,
            user_id=ctx.actor_user_id,
            project_role="Owner",
        )
    )
    db.commit()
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
        project.project_name = changes["project_name"]
    if "description" in changes:
        project.description = changes["description"]
    db.commit()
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
        .order_by(ProjectMember.membership_id)
    ).all()
    return [
        {
            "user_id": m.user_id,
            "full_name": m.user.full_name,
            "username": m.user.username,
            "email": m.user.email,
            "project_role": m.project_role,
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
    if user_id == project.owner_id:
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
        .join(User, User.user_id == ProjectMember.user_id)
        .where(ProjectMember.project_id == project_id, User.email == email)
    ):
        raise HTTPException(409, "This person is already a project member.")

    pending = db.scalar(
        select(ProjectInvitation).where(
            ProjectInvitation.project_id == project_id,
            ProjectInvitation.invited_email == email,
            ProjectInvitation.status == "pending",
        )
    )
    if pending:
        if pending.expires_at > utcnow():
            raise HTTPException(
                409,
                "An invitation is already pending for this email. Cancel it first to send a new one.",
            )
        pending.status = "expired"
        db.flush()

    token = security.new_token()
    invitation = ProjectInvitation(
        project_id=project_id,
        invited_email=email,
        invited_by=inviter.user_id,
        invitation_token=security.hash_token(token),
        expires_at=utcnow() + timedelta(hours=config.INVITATION_HOURS),
    )
    db.add(invitation)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An invitation is already pending for this email.")

    invited_user = db.scalar(select(User).where(User.email == email))
    if invited_user is not None:
        db.add(
            Notification(
                user_id=invited_user.user_id,
                type="project_invite",
                title=f"Invitation to {project.project_name}",
                body=f"{inviter.full_name} invited you to join {project.project_name} ({project.category}).",
                link_path=f"/projects/{project.project_id}/members",
            )
        )
        db.commit()

    try:
        emailer.send_email(
            email,
            f"{inviter.full_name} invited you to {project.project_name} on BugSense",
            f"You were invited to the {project.category} project '{project.project_name}'.\n\n"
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
        "invitation_id": invitation.invitation_id,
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
    rows = db.scalars(
        select(ProjectInvitation)
        .where(ProjectInvitation.project_id == project_id)
        .order_by(ProjectInvitation.invitation_id.desc())
    ).all()
    return [
        {
            "invitation_id": i.invitation_id,
            "email": i.invited_email,
            "status": "expired" if i.status == "pending" and i.expires_at < utcnow() else i.status,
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
            ProjectInvitation.invitation_token == security.hash_token(token)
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
def preview_invitation(token: str, db: Session = Depends(get_db)):
    """Public: lets the frontend decide between the Login and Register pages."""
    invitation = _usable_invitation(db, token)
    return {
        "email": invitation.invited_email,
        "project_name": invitation.project.project_name,
        "category": invitation.project.category,
        "invited_by": invitation.inviter.full_name,
        "account_exists": db.scalar(
            select(User.user_id).where(User.email == invitation.invited_email)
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
    if invitation.invited_email != user.email:
        raise HTTPException(403, "This invitation was sent to a different email address.")
    claimed = db.execute(
        update(ProjectInvitation)
        .where(
            ProjectInvitation.invitation_id == invitation.invitation_id,
            ProjectInvitation.status == "pending",
        )
        .values(status="accepted")
    )
    if claimed.rowcount != 1:
        raise HTTPException(410, "This invitation has already been used.")
    db.add(
        ProjectMember(
            project_id=invitation.project_id,
            user_id=user.user_id,
            project_role="Member",
        )
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "You are already a member of this project.")
    return {"message": "You joined the project.", "project_id": invitation.project_id}
