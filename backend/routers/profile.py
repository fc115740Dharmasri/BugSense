import secrets

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend import config, security
from backend.database import get_db
from backend.deps import current_user
from backend.models import Project, ProjectMember, User, UserProfile
from backend.schemas import ProfileIn
from backend.serializers import project_json, user_json

router = APIRouter(prefix="/api/profile", tags=["profile"])
MAX_PICTURE_BYTES = 2 * 1024 * 1024


def _profile_response(db: Session, user: User) -> dict:
    projects = db.scalars(select(Project).join(ProjectMember, ProjectMember.project_id == Project.project_id)
                          .where(ProjectMember.user_id == user.user_id)).all()
    return {**user_json(user), "projects": [project_json(db, p, user) for p in projects]}


def _extension(data: bytes) -> str | None:
    """Trust the file content, not the file name."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


@router.get("")
def get_profile(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _profile_response(db, user)


@router.put("")
def update_profile(data: ProfileIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    user = db.merge(user)
    user.profile = user.profile or UserProfile()
    changes = data.model_dump(exclude_unset=True)
    if changes.get("full_name"):
        user.full_name = changes["full_name"]
    if changes.get("email") and changes["email"].lower() != user.email:
        if not security.verify_password(changes.get("current_password") or "", user.password_hash):
            raise HTTPException(400, "Enter your current password to change the email.")
        email = changes["email"].lower()
        if db.scalar(select(User).where(User.email == email)):
            raise HTTPException(409, "Email is already registered.")
        user.email = email
    for field in ("role", "about_me"):
        if field in changes:
            setattr(user.profile, field, changes[field])
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "Email is already registered.")
    return _profile_response(db, user)


@router.post("/picture")
def upload_picture(file: UploadFile = File(...), user: User = Depends(current_user),
                   db: Session = Depends(get_db)):
    data = file.file.read(MAX_PICTURE_BYTES + 1)
    if len(data) > MAX_PICTURE_BYTES:
        raise HTTPException(413, "Picture must be 2 MB or smaller.")
    extension = _extension(data)
    if extension is None:
        raise HTTPException(415, "Upload a PNG, JPEG or WEBP image.")
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    name = f"{secrets.token_hex(16)}.{extension}"
    (config.UPLOAD_DIR / name).write_bytes(data)

    user = db.merge(user)
    user.profile = user.profile or UserProfile()
    old = user.profile.profile_picture
    user.profile.profile_picture = name
    db.commit()
    if old:
        (config.UPLOAD_DIR / old).unlink(missing_ok=True)
    return {"profile_picture_url": f"/uploads/{name}"}
