"""Single User profile (/api/profile) and Collaboration Team & Member management
(/api/collaboration/*) with Leader-only RBAC and non-removable Team Leader protection.
"""
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend import config, security
from backend.database import get_db
from backend.deps import (AuthContext, current_user, get_auth_context,
                          require_collab, require_collab_leader)
from backend.models import (CollaborationAccount, CollaborationMember,
                            Notification, Project, ProjectMember, User,
                            UserSession, utcnow)
from backend.schemas import (CollabMemberCreateIn, CollabMemberUpdateIn,
                             CollabProfileUpdateIn, ProfileIn)
from backend.serializers import collab_profile_json, project_json, user_json

router = APIRouter(prefix="/api", tags=["profile & collaboration"])
MAX_PICTURE_BYTES = 2 * 1024 * 1024
upload_limiter = security.RateLimiter(limit=20, window_seconds=15 * 60)


def _safe_unlink_upload(stored_path: str | None) -> None:
    """Safely delete a previously uploaded file strictly confined inside UPLOAD_DIR."""
    if not stored_path:
        return
    base_name = Path(stored_path.removeprefix("/uploads/")).name
    if not base_name or base_name in (".", ".."):
        return
    upload_root = config.UPLOAD_DIR.resolve()
    target = (upload_root / base_name).resolve()
    if target.parent == upload_root:
        target.unlink(missing_ok=True)


def _profile_response(db: Session, user: User, ctx: AuthContext) -> dict:
    projects = db.scalars(
        select(Project)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(ProjectMember.user_id == user.id, Project.collaboration_id.is_(None))
    ).all()
    return {**user_json(user), "projects": [project_json(db, p, ctx) for p in projects]}


def _extension(data: bytes) -> str | None:
    """Trust the file content magic bytes, not the file name."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def _save_upload(file: UploadFile) -> str:
    data = file.file.read(MAX_PICTURE_BYTES + 1)
    if len(data) > MAX_PICTURE_BYTES:
        raise HTTPException(413, "Picture must be 2 MB or smaller.")
    extension = _extension(data)
    if extension is None:
        raise HTTPException(415, "Upload a PNG, JPEG or WEBP image.")
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    name = f"{secrets.token_hex(16)}.{extension}"
    (config.UPLOAD_DIR / name).write_bytes(data)
    return name


# --------------------------------------------------------------------------- #
# Single User Profile
# --------------------------------------------------------------------------- #
@router.get("/profile")
def get_profile(
    ctx: AuthContext = Depends(get_auth_context),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    return _profile_response(db, user, ctx)


@router.put("/profile")
def update_profile(
    data: ProfileIn,
    ctx: AuthContext = Depends(get_auth_context),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    user = db.merge(user)
    changes = data.model_dump(exclude_unset=True)
    if changes.get("full_name"):
        user.full_name = changes["full_name"]
    if changes.get("email") and changes["email"].lower() != user.email.lower():
        if not security.verify_password(changes.get("current_password") or "", user.password_hash):
            raise HTTPException(400, "Enter your current password to change the email.")
        email = changes["email"].lower()
        if db.scalar(select(User).where(func.lower(User.email) == email)):
            raise HTTPException(409, "Email is already registered.")
        user.email = email
    if "role" in changes:
        user.role = changes["role"] or "Developer"
    if "about_me" in changes:
        user.about = changes["about_me"] if changes["about_me"] is not None else ""
    user.updated_at = utcnow()
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email is already registered.")
    return _profile_response(db, user, ctx)


@router.post("/profile/picture")
def upload_picture(
    file: UploadFile = File(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    upload_limiter.hit(f"user:{user.id}")
    name = _save_upload(file)
    user = db.merge(user)
    old = user.avatar_url
    user.avatar_url = name
    user.updated_at = utcnow()
    db.commit()
    _safe_unlink_upload(old)
    return {"profile_picture_url": f"/uploads/{name}"}


# --------------------------------------------------------------------------- #
# Collaboration Profile & Team Members (Leader-only mutations; hidden leaderUsername)
# --------------------------------------------------------------------------- #
@router.get("/collaboration/profile")
def get_collab_profile(
    ctx: AuthContext = Depends(require_collab),
    db: Session = Depends(get_db),
):
    collab = db.get(CollaborationAccount, ctx.collaboration.id)
    return collab_profile_json(
        collab,
        is_team_leader=ctx.is_team_leader,
        active_member_email=ctx.active_member_email,
    )


@router.put("/collaboration/profile")
def update_collab_profile(
    data: CollabProfileUpdateIn,
    ctx: AuthContext = Depends(require_collab_leader),
    db: Session = Depends(get_db),
):
    collab = db.get(CollaborationAccount, ctx.collaboration.id)
    changes = data.model_dump(exclude_unset=True)
    if "team_name" in changes:
        collab.team_name = (changes["team_name"] or "").strip()
    if "team_title" in changes:
        collab.title = (changes["team_title"] or "").strip()
    if "team_description" in changes:
        collab.description = (changes["team_description"] or "").strip()
    collab.updated_at = utcnow()
    db.commit()
    db.refresh(collab)
    return collab_profile_json(
        collab,
        is_team_leader=True,
        active_member_email=ctx.active_member_email,
    )


@router.post("/collaboration/avatar")
def upload_collab_avatar(
    file: UploadFile = File(...),
    ctx: AuthContext = Depends(require_collab_leader),
    db: Session = Depends(get_db),
):
    upload_limiter.hit(f"collab:{ctx.collaboration.id}")
    name = _save_upload(file)
    collab = db.get(CollaborationAccount, ctx.collaboration.id)
    old = collab.team_picture
    collab.team_picture = name
    collab.updated_at = utcnow()
    db.commit()
    _safe_unlink_upload(old)
    return {"teamPicture": f"/uploads/{name}"}


@router.post("/collaboration/members", status_code=201)
def add_collab_member(
    data: CollabMemberCreateIn,
    ctx: AuthContext = Depends(require_collab_leader),
    db: Session = Depends(get_db),
):
    collab = db.get(CollaborationAccount, ctx.collaboration.id)
    email = data.email.lower() if data.email else None
    if email:
        existing = db.scalar(
            select(CollaborationMember).where(
                CollaborationMember.collaboration_id == collab.id,
                func.lower(CollaborationMember.email) == email,
            )
        )
        if existing is not None:
            raise HTTPException(409, "A team member with this email already exists.")

    now = utcnow()
    member = CollaborationMember(
        collaboration_id=collab.id,
        user_id=None,
        name=data.name.strip(),
        email=email,
        role=(data.role or "").strip() or "Member",
        is_leader=False,
        email_verified=False,
        created_at=now,
        updated_at=now,
    )
    db.add(member)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A team member with this email already exists.")

    db.refresh(collab)
    return collab_profile_json(
        collab, is_team_leader=True, active_member_email=ctx.active_member_email
    )


@router.put("/collaboration/members/{member_id}")
def update_collab_member(
    member_id: int,
    data: CollabMemberUpdateIn,
    ctx: AuthContext = Depends(require_collab_leader),
    db: Session = Depends(get_db),
):
    collab = db.get(CollaborationAccount, ctx.collaboration.id)
    member = db.get(CollaborationMember, member_id)
    if member is None or member.collaboration_id != collab.id:
        raise HTTPException(404, "Team member not found.")

    new_email = data.email.lower() if data.email else None
    if new_email and new_email != (member.email or "").lower():
        dup = db.scalar(
            select(CollaborationMember).where(
                CollaborationMember.collaboration_id == collab.id,
                func.lower(CollaborationMember.email) == new_email,
                CollaborationMember.id != member.id,
            )
        )
        if dup is not None:
            raise HTTPException(409, "Another team member already uses this email.")

    old_email = member.email
    member.name = data.name.strip()
    member.role = (data.role or "").strip() or ("Leader / Manager" if member.is_leader else "Member")
    if new_email != (old_email.lower() if old_email else None):
        member.email = new_email
        if not member.is_leader:
            member.email_verified = False
            member.verified_at = None
            if old_email:
                db.execute(
                    delete(UserSession).where(
                        UserSession.collaboration_id == collab.id,
                        UserSession.is_team_leader.is_(False),
                        func.lower(UserSession.active_member_email) == old_email.lower(),
                    )
                )
    member.updated_at = utcnow()
    db.commit()
    db.refresh(collab)
    return collab_profile_json(
        collab, is_team_leader=True, active_member_email=ctx.active_member_email
    )


@router.post("/collaboration/members/{member_id}/verify-email")
def verify_collab_member_email(
    member_id: int,
    ctx: AuthContext = Depends(require_collab_leader),
    db: Session = Depends(get_db),
):
    collab = db.get(CollaborationAccount, ctx.collaboration.id)
    member = db.get(CollaborationMember, member_id)
    if member is None or member.collaboration_id != collab.id:
        raise HTTPException(404, "Team member not found.")
    if not member.email:
        raise HTTPException(400, "Add an email address for this member before verifying.")

    now = utcnow()
    member.email_verified = True
    member.verified_at = now
    member.updated_at = now
    db.add(
        Notification(
            collaboration_id=collab.id,
            type="member_verified",
            title="Team Member Email Verified",
            body=f"{member.name} ({member.email}) is now authorized for shared collaboration login.",
            link_path="/profile",
            created_at=now,
        )
    )
    db.commit()
    db.refresh(collab)
    return collab_profile_json(
        collab, is_team_leader=True, active_member_email=ctx.active_member_email
    )


@router.delete("/collaboration/members/{member_id}")
def remove_collab_member(
    member_id: int,
    ctx: AuthContext = Depends(require_collab_leader),
    db: Session = Depends(get_db),
):
    collab = db.get(CollaborationAccount, ctx.collaboration.id)
    member = db.get(CollaborationMember, member_id)
    if member is None or member.collaboration_id != collab.id:
        raise HTTPException(404, "Team member not found.")
    if member.is_leader:
        raise HTTPException(403, "The Team Leader cannot be removed.")

    removed_email = member.email
    db.delete(member)
    if removed_email:
        db.execute(
            delete(UserSession).where(
                UserSession.collaboration_id == collab.id,
                UserSession.is_team_leader.is_(False),
                func.lower(UserSession.active_member_email) == removed_email.lower(),
            )
        )
    db.commit()
    db.refresh(collab)
    return collab_profile_json(
        collab, is_team_leader=True, active_member_email=ctx.active_member_email
    )
