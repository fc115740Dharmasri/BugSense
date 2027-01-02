"""Authentication, 6-Digit Email OTP, Single User & Collaboration Account Registration,
Unified Login (Single, Team Leader, 3-Step Shared Account OTP), Session & Password Reset.
"""
from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend import config, emailer, otp_service, security
from backend.database import get_db
from backend.deps import AuthContext, get_auth_context, get_token
from backend.models import (CollaborationAccount, CollaborationMember,
                            PasswordResetToken, SharedLoginChallenge, User,
                            UserSession, utcnow)
from backend.schemas import (CollaborationRegisterIn, ForgotPasswordIn,
                             LoginIn, OtpSendIn, RegisterIn, ResetPasswordIn,
                             SharedRequestOtpIn, SharedVerifyOtpIn)
from backend.serializers import auth_me_json, collab_profile_json, user_json

router = APIRouter(prefix="/api/auth", tags=["auth"])
login_limiter = security.RateLimiter(limit=10, window_seconds=15 * 60)
reset_limiter = security.RateLimiter(limit=5, window_seconds=15 * 60)
reset_ip_limiter = security.RateLimiter(limit=15, window_seconds=15 * 60)
otp_ip_limiter = security.RateLimiter(limit=20, window_seconds=15 * 60)
register_limiter = security.RateLimiter(limit=20, window_seconds=15 * 60)
shared_otp_limiter = security.RateLimiter(limit=10, window_seconds=15 * 60)


def _username_taken(db: Session, username: str) -> bool:
    u = username.strip().lower()
    if db.scalar(select(User.id).where(func.lower(User.username) == u)):
        return True
    if db.scalar(
        select(CollaborationAccount.id).where(
            func.lower(CollaborationAccount.shared_username) == u
        )
    ):
        return True
    return False


@router.post("/otp/send")
def send_otp(data: OtpSendIn, request: Request, db: Session = Depends(get_db)):
    """Send a 6-digit email verification OTP after pre-checking identifier availability."""
    otp_ip_limiter.hit(security.client_ip(request))
    email = data.email.strip().lower()

    if data.purpose == "single_register":
        if data.username and _username_taken(db, data.username):
            raise HTTPException(409, "Username is already taken.")
        if db.scalar(select(User.id).where(func.lower(User.email) == email)):
            raise HTTPException(409, "Email is already registered.")
    elif data.purpose == "collab_leader_register":
        if data.leader_username and _username_taken(db, data.leader_username):
            raise HTTPException(409, "Leader username is already taken.")
        if data.shared_username and _username_taken(db, data.shared_username):
            raise HTTPException(409, "Shared username is already taken.")
        if (
            data.leader_username
            and data.shared_username
            and data.leader_username.strip().lower() == data.shared_username.strip().lower()
        ):
            raise HTTPException(422, "Leader username and shared username must be different.")
        if db.scalar(select(User.id).where(func.lower(User.email) == email)):
            raise HTTPException(409, "Leader email is already registered.")

    code, expires_in = otp_service.issue_otp(db, email=email, purpose=data.purpose)
    payload = {
        "message": f"A 6-digit verification code has been sent to {email}.",
        "email": email,
        "expires_in": expires_in,
    }
    if config.DEV_EXPOSE_OTP:
        payload["dev_otp"] = code
    return payload


@router.post("/register", status_code=201)
def register(data: RegisterIn, request: Request, db: Session = Depends(get_db)):
    """Register a Single User account (requires verified 6-digit email OTP when enabled)."""
    register_limiter.hit(security.client_ip(request))
    email = data.email.lower()
    if _username_taken(db, data.username):
        raise HTTPException(409, "Username is already taken.")
    if db.scalar(select(User).where(func.lower(User.email) == email)):
        raise HTTPException(409, "Email is already registered.")

    verified = False
    if config.REQUIRE_REGISTRATION_OTP or data.otp is not None:
        if not data.otp:
            raise HTTPException(422, "A 6-digit email verification OTP is required.")
        otp_service.verify_and_consume_otp(
            db, email=email, purpose="single_register", otp=data.otp
        )
        verified = True

    now = utcnow()
    user = User(
        username=data.username,
        full_name=data.full_name,
        email=email,
        password_hash=security.hash_password(data.password),
        account_type="single",
        role="Developer",
        about="",
        email_verified=verified,
        email_verified_at=now if verified else None,
        created_at=now,
        updated_at=now,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Username or email is already registered.")
    db.refresh(user)
    return {
        "message": "Email verified and account created. You can now log in.",
        "user": user_json(user),
    }


@router.post("/register/collaboration", status_code=201)
def register_collaboration(
    data: CollaborationRegisterIn, request: Request, db: Session = Depends(get_db)
):
    """Register a Collaboration Account with separate Team Leader & Shared credentials
    after verifying the Team Leader's email via 6-digit OTP.
    """
    register_limiter.hit(security.client_ip(request))
    leader_email = data.leader_email.lower()
    leader_username = data.leader_username.lower()
    shared_username = data.shared_username.lower()

    if _username_taken(db, leader_username):
        raise HTTPException(409, "Leader username is already taken.")
    if _username_taken(db, shared_username):
        raise HTTPException(409, "Shared username is already taken.")
    if db.scalar(select(User).where(func.lower(User.email) == leader_email)):
        raise HTTPException(409, "Leader email is already registered.")

    otp_service.verify_and_consume_otp(
        db, email=leader_email, purpose="collab_leader_register", otp=data.otp
    )

    now = utcnow()
    leader_user = User(
        username=leader_username,
        full_name=data.leader_name,
        email=leader_email,
        password_hash=security.hash_password(data.leader_password),
        account_type="collaboration_leader",
        role="Leader / Manager",
        about="",
        email_verified=True,
        email_verified_at=now,
        created_at=now,
        updated_at=now,
    )
    db.add(leader_user)
    db.flush()

    collab = CollaborationAccount(
        leader_user_id=leader_user.id,
        team_name=data.team_name,
        title="",
        description="",
        team_picture=None,
        shared_username=shared_username,
        shared_password_hash=security.hash_password(data.shared_password),
        created_at=now,
        updated_at=now,
    )
    db.add(collab)
    db.flush()

    leader_member = CollaborationMember(
        collaboration_id=collab.id,
        user_id=leader_user.id,
        name=data.leader_name,
        email=leader_email,
        role="Leader / Manager",
        is_leader=True,
        email_verified=True,
        verified_at=now,
        created_at=now,
        updated_at=now,
    )
    db.add(leader_member)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Username or email is already registered.")

    db.refresh(collab)
    return {
        "message": "Leader email verified and collaboration account created. You can now log in.",
        "account": collab_profile_json(collab, is_team_leader=True, active_member_email=leader_email),
    }


@router.post("/login")
def login(data: LoginIn, request: Request, db: Session = Depends(get_db)):
    """Unified login supporting:
    1) Single User -> authenticated session
    2) Collaboration Team Leader (leaderUsername + leaderPassword) -> authenticated leader session
    3) Collaboration Shared Account (sharedUsername + sharedPassword) -> step='member_email' challenge
    """
    username = data.username.strip().lower()
    key = f"{request.client.host if request.client else '-'}:{username}"
    login_limiter.check(key)

    # Path 1 & 2: Individual User or Collaboration Team Leader
    user = db.scalar(select(User).where(func.lower(User.username) == username))
    if user is not None:
        if not security.verify_password(data.password, user.password_hash):
            login_limiter.add(key)
            raise HTTPException(401, "Invalid username or password.")
        login_limiter.reset(key)

        collab = db.scalar(
            select(CollaborationAccount).where(
                CollaborationAccount.leader_user_id == user.id
            )
        )
        now = utcnow()
        token = security.new_token()
        db.execute(delete(UserSession).where(UserSession.expires_at < now))
        db.add(
            UserSession(
                token_jti=security.hash_token(token),
                user_id=user.id,
                collaboration_id=collab.id if collab else None,
                is_team_leader=bool(collab is not None),
                active_member_email=user.email,
                expires_at=now + timedelta(hours=config.SESSION_HOURS),
                created_at=now,
            )
        )
        db.commit()

        if collab is not None:
            db.refresh(collab)
            return {
                "step": "authenticated",
                "access_token": token,
                "token_type": "bearer",
                "account": collab_profile_json(
                    collab, is_team_leader=True, active_member_email=user.email
                ),
            }
        return {
            "step": "authenticated",
            "access_token": token,
            "token_type": "bearer",
            "user": user_json(user),
            "account": {**user_json(user), "accountType": "single", "isTeamLeader": False},
        }

    # Path 3: Shared Collaboration Account Credentials -> MUST NOT issue full session yet
    collab = db.scalar(
        select(CollaborationAccount).where(
            func.lower(CollaborationAccount.shared_username) == username
        )
    )
    if collab is not None:
        if not security.verify_password(data.password, collab.shared_password_hash):
            login_limiter.add(key)
            raise HTTPException(401, "Invalid username or password.")
        login_limiter.reset(key)

        now = utcnow()
        db.execute(delete(SharedLoginChallenge).where(SharedLoginChallenge.expires_at < now))
        challenge_token = security.new_token()
        ttl_seconds = config.CHALLENGE_TTL_MINUTES * 60
        db.add(
            SharedLoginChallenge(
                token_hash=security.hash_token(challenge_token),
                collaboration_id=collab.id,
                expires_at=now + timedelta(seconds=ttl_seconds),
                created_at=now,
            )
        )
        db.commit()
        return {
            "step": "member_email",
            "challenge_token": challenge_token,
            "expires_in": ttl_seconds,
            "team_name": collab.team_name,
            "message": (
                "Shared account login requires verification with an authorized and "
                "verified team member email address."
            ),
        }

    # Constant-time dummy check so non-existent usernames take similar time
    security.verify_password(data.password, None)
    login_limiter.add(key)
    raise HTTPException(401, "Invalid username or password.")


def _load_valid_challenge(db: Session, challenge_token: str) -> SharedLoginChallenge:
    challenge = db.get(SharedLoginChallenge, security.hash_token(challenge_token))
    if challenge is None or challenge.expires_at <= utcnow():
        raise HTTPException(401, "Shared login verification session expired. Please log in again.")
    return challenge


@router.post("/login/shared/request-otp")
def shared_login_request_otp(
    data: SharedRequestOtpIn, request: Request, db: Session = Depends(get_db)
):
    """Step 2 of Shared Collaboration Login: confirm email belongs to an authorized AND
    verified team member of this collaboration, then send a 6-digit OTP.
    """
    ip = security.client_ip(request)
    token_key = security.hash_token(data.challenge_token)[:16]
    shared_otp_limiter.hit(f"req:{ip}:{token_key}")
    challenge = _load_valid_challenge(db, data.challenge_token)
    email = data.member_email.strip().lower()

    member = db.scalar(
        select(CollaborationMember).where(
            CollaborationMember.collaboration_id == challenge.collaboration_id,
            func.lower(CollaborationMember.email) == email,
        )
    )
    if member is None:
        raise HTTPException(
            403,
            "Unauthorized email. Only registered team members can access this shared account.",
        )
    if not member.email_verified:
        raise HTTPException(
            403,
            "This email address is not verified yet. Ask the Team Leader to verify it on the Profile page.",
        )

    code, expires_in = otp_service.issue_otp(
        db,
        email=email,
        purpose="shared_login",
        collaboration_id=challenge.collaboration_id,
    )
    payload = {
        "step": "otp",
        "email": email,
        "expires_in": expires_in,
        "message": f"A 6-digit verification code has been sent to {email}.",
    }
    if config.DEV_EXPOSE_OTP:
        payload["dev_otp"] = code
    return payload


@router.post("/login/shared/verify-otp")
def shared_login_verify_otp(
    data: SharedVerifyOtpIn, request: Request, db: Session = Depends(get_db)
):
    """Step 3 of Shared Collaboration Login: verify 6-digit OTP and issue member session."""
    ip = security.client_ip(request)
    token_key = security.hash_token(data.challenge_token)[:16]
    shared_otp_limiter.hit(f"ver:{ip}:{token_key}")
    challenge = _load_valid_challenge(db, data.challenge_token)
    email = data.member_email.strip().lower()

    member = db.scalar(
        select(CollaborationMember).where(
            CollaborationMember.collaboration_id == challenge.collaboration_id,
            func.lower(CollaborationMember.email) == email,
        )
    )
    if member is None or not member.email_verified:
        raise HTTPException(403, "Unauthorized or unverified team member email.")

    otp_service.verify_and_consume_otp(
        db,
        email=email,
        purpose="shared_login",
        otp=data.otp,
        collaboration_id=challenge.collaboration_id,
    )

    # Consume challenge token (single use)
    db.execute(
        delete(SharedLoginChallenge).where(
            SharedLoginChallenge.token_hash == challenge.token_hash
        )
    )

    collab = db.get(CollaborationAccount, challenge.collaboration_id)
    now = utcnow()
    token = security.new_token()
    db.execute(delete(UserSession).where(UserSession.expires_at < now))
    db.add(
        UserSession(
            token_jti=security.hash_token(token),
            user_id=None,
            collaboration_id=collab.id,
            is_team_leader=False,
            active_member_email=email,
            expires_at=now + timedelta(hours=config.SESSION_HOURS),
            created_at=now,
        )
    )
    db.commit()
    db.refresh(collab)

    return {
        "step": "authenticated",
        "access_token": token,
        "token_type": "bearer",
        "account": collab_profile_json(
            collab, is_team_leader=False, active_member_email=email
        ),
    }


@router.post("/logout")
def logout(token: str = Depends(get_token), db: Session = Depends(get_db)):
    db.execute(delete(UserSession).where(UserSession.token_jti == security.hash_token(token)))
    db.commit()
    return {"message": "Logged out."}


@router.get("/me")
def me(ctx: AuthContext = Depends(get_auth_context)):
    return auth_me_json(ctx)


@router.post("/forgot-password")
def forgot_password(
    data: ForgotPasswordIn,
    request: Request,
    tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    reset_ip_limiter.hit(f"fp:{security.client_ip(request)}")
    email = data.email.lower()
    reset_limiter.check(email)
    reset_limiter.add(email)
    user = db.scalar(select(User).where(func.lower(User.email) == email))
    payload = {"message": "If that email is registered, a reset link has been sent."}
    if user:
        now = utcnow()
        token = security.new_token()
        db.execute(
            delete(PasswordResetToken).where(
                or_(
                    PasswordResetToken.user_id == user.id,
                    PasswordResetToken.expires_at < now,
                )
            )
        )
        db.add(
            PasswordResetToken(
                token_hash=security.hash_token(token),
                user_id=user.id,
                expires_at=now + timedelta(minutes=config.PASSWORD_RESET_MINUTES),
                created_at=now,
            )
        )
        db.commit()
        tasks.add_task(
            emailer.send_email,
            email,
            "Reset your BugSense password",
            f"Reset your password within {config.PASSWORD_RESET_MINUTES} minutes:\n"
            f"{config.FRONTEND_URL}/reset-password?token={token}",
        )
        if config.DEV_EXPOSE_OTP:
            payload["dev_reset_token"] = token
    return payload


@router.post("/reset-password")
def reset_password(data: ResetPasswordIn, request: Request, db: Session = Depends(get_db)):
    reset_ip_limiter.hit(f"rp:{security.client_ip(request)}")
    reset = db.get(PasswordResetToken, security.hash_token(data.token))
    if reset is None or reset.expires_at < utcnow():
        raise HTTPException(400, "This reset link is invalid or has expired.")
    used = db.execute(
        delete(PasswordResetToken).where(PasswordResetToken.token_hash == reset.token_hash)
    )
    if used.rowcount != 1:
        raise HTTPException(400, "This reset link is invalid or has expired.")
    target_user = db.get(User, reset.user_id)
    target_user.password_hash = security.hash_password(data.password)
    target_user.updated_at = utcnow()
    db.execute(delete(UserSession).where(UserSession.user_id == reset.user_id))
    db.commit()
    return {"message": "Password changed. Please log in."}
