from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from sqlalchemy import delete, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend import config, emailer, security
from backend.database import get_db
from backend.deps import current_user, get_token
from backend.models import PasswordResetToken, User, UserProfile, UserSession, utcnow
from backend.schemas import ForgotPasswordIn, LoginIn, RegisterIn, ResetPasswordIn
from backend.serializers import user_json

router = APIRouter(prefix="/api/auth", tags=["auth"])
login_limiter = security.RateLimiter(limit=5, window_seconds=15 * 60)
reset_limiter = security.RateLimiter(limit=3, window_seconds=15 * 60)


@router.post("/register", status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.scalar(select(User).where(User.username == data.username)):
        raise HTTPException(409, "Username is already taken.")
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email is already registered.")
    user = User(username=data.username, full_name=data.full_name, email=email,
                password_hash=security.hash_password(data.password), profile=UserProfile())
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "Username or email is already registered.")
    return {"message": "Account created. You can now log in.", "user": user_json(user)}


@router.post("/login")
def login(data: LoginIn, request: Request, db: Session = Depends(get_db)):
    username = data.username.strip().lower()
    key = f"{request.client.host if request.client else '-'}:{username}"
    login_limiter.check(key)
    user = db.scalar(select(User).where(User.username == username))
    if not security.verify_password(data.password, user.password_hash if user else None):
        login_limiter.add(key)
        raise HTTPException(401, "Invalid username or password.")
    login_limiter.reset(key)

    token = security.new_token()
    db.execute(delete(UserSession).where(UserSession.expires_at < utcnow()))
    db.add(UserSession(token_hash=security.hash_token(token), user_id=user.user_id,
                       expires_at=utcnow() + timedelta(hours=config.SESSION_HOURS)))
    db.commit()
    return {"access_token": token, "token_type": "bearer", "user": user_json(user)}


@router.post("/logout")
def logout(token: str = Depends(get_token), db: Session = Depends(get_db)):
    db.execute(delete(UserSession).where(UserSession.token_hash == security.hash_token(token)))
    db.commit()
    return {"message": "Logged out."}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return user_json(user)


@router.post("/forgot-password")
def forgot_password(data: ForgotPasswordIn, tasks: BackgroundTasks, db: Session = Depends(get_db)):
    email = data.email.lower()
    reset_limiter.check(email)
    reset_limiter.add(email)
    user = db.scalar(select(User).where(User.email == email))
    if user:
        token = security.new_token()
        db.execute(delete(PasswordResetToken).where(or_(
            PasswordResetToken.user_id == user.user_id, PasswordResetToken.expires_at < utcnow())))
        db.add(PasswordResetToken(
            token_hash=security.hash_token(token), user_id=user.user_id,
            expires_at=utcnow() + timedelta(minutes=config.PASSWORD_RESET_MINUTES)))
        db.commit()
        tasks.add_task(emailer.send_email, email, "Reset your BugSense password",
                       f"Reset your password within {config.PASSWORD_RESET_MINUTES} minutes:\n"
                       f"{config.FRONTEND_URL}/reset-password?token={token}")
    # same answer either way, so registered emails are not revealed
    return {"message": "If that email is registered, a reset link has been sent."}


@router.post("/reset-password")
def reset_password(data: ResetPasswordIn, db: Session = Depends(get_db)):
    reset = db.get(PasswordResetToken, security.hash_token(data.token))
    if reset is None or reset.expires_at < utcnow():
        raise HTTPException(400, "This reset link is invalid or has expired.")
    # single use: only the request that deletes the row may continue
    used = db.execute(delete(PasswordResetToken).where(PasswordResetToken.token_hash == reset.token_hash))
    if used.rowcount != 1:
        raise HTTPException(400, "This reset link is invalid or has expired.")
    db.get(User, reset.user_id).password_hash = security.hash_password(data.password)
    db.execute(delete(UserSession).where(UserSession.user_id == reset.user_id))
    db.commit()
    return {"message": "Password changed. Please log in."}
