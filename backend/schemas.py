from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, Field, StringConstraints, field_validator, model_validator

from backend.models import CATEGORIES, KEY_TO_DISPLAY_CATEGORY
from src.nlp.vectorizer import normalize_project_name

Username = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^[A-Za-z0-9_.-]{3,64}$"),
]
# Single-line fields forbid CR/LF/NUL control characters (prevents header/log injection)
Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=150, pattern=r"^[^\r\n\x00]+$"),
]
Summary = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=500, pattern=r"^[^\r\n\x00]+$"),
]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=0, max_length=100000)]
Password = Annotated[str, Field(min_length=8, max_length=128)]
Category = Literal[
    "Firefox",
    "VS Code",
    "Apache",
    "Eclipse",
    "KDE",
    "Chromium",
    "Firefox for Android",
]
OtpPurpose = Literal[
    "single_register",
    "collab_leader_register",
    "shared_login",
    "member_email_verify",
    "password_reset",
]


def normalize_category_display(value: str) -> str:
    """Accept canonical key ('vscode', 'firefox_android') or display name ('VS Code')."""
    if value in CATEGORIES:
        return value
    try:
        key = normalize_project_name(str(value))
        return KEY_TO_DISPLAY_CATEGORY[key]
    except ValueError as exc:
        raise ValueError(
            f"Unsupported category '{value}'. Supported categories: {', '.join(CATEGORIES)}."
        ) from exc


class _Confirmed(BaseModel):
    password: Password
    confirm_password: str

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("Password and Confirm Password do not match.")
        return self


class OtpSendIn(BaseModel):
    email: EmailStr
    purpose: OtpPurpose = "single_register"
    username: str | None = None
    leader_username: str | None = None
    shared_username: str | None = None


class RegisterIn(_Confirmed):
    username: Username
    full_name: Name
    email: EmailStr
    otp: str | None = Field(None, min_length=6, max_length=6)


class CollaborationRegisterIn(BaseModel):
    team_name: Name
    leader_name: Name
    leader_email: EmailStr
    leader_username: Username
    leader_password: Password
    confirm_leader_password: str
    shared_username: Username
    shared_password: Password
    confirm_password: str
    otp: str = Field(..., min_length=6, max_length=6)

    @model_validator(mode="after")
    def validate_collaboration(self):
        if self.leader_password != self.confirm_leader_password:
            raise ValueError("Leader passwords do not match.")
        if self.shared_password != self.confirm_password:
            raise ValueError("Shared passwords do not match.")
        if self.leader_username.lower() == self.shared_username.lower():
            raise ValueError("Leader username and shared username must be different.")
        return self


class LoginIn(BaseModel):
    username: str = Field(max_length=100)
    password: str = Field(max_length=128)


class SharedRequestOtpIn(BaseModel):
    challenge_token: str = Field(min_length=10, max_length=256)
    member_email: EmailStr


class SharedVerifyOtpIn(BaseModel):
    challenge_token: str = Field(min_length=10, max_length=256)
    member_email: EmailStr
    otp: str = Field(..., min_length=6, max_length=6)


class ForgotPasswordIn(BaseModel):
    email: EmailStr


class ResetPasswordIn(_Confirmed):
    token: str


class ProfileIn(BaseModel):
    full_name: Name | None = None
    email: EmailStr | None = None
    role: str | None = Field(None, max_length=80)
    about_me: str | None = Field(None, max_length=2000)
    current_password: str | None = None   # required only when changing email


class CollabProfileUpdateIn(BaseModel):
    team_name: str | None = Field(None, max_length=150)
    team_title: str | None = Field(None, max_length=150)
    team_description: str | None = Field(None, max_length=2000)


class CollabMemberCreateIn(BaseModel):
    name: Name
    email: EmailStr | None = None
    role: str | None = Field(None, max_length=80)

    @field_validator("email", mode="before")
    @classmethod
    def empty_email_to_none(cls, v):
        if v is None or str(v).strip() == "":
            return None
        return str(v).strip()


class CollabMemberUpdateIn(BaseModel):
    name: Name
    email: EmailStr | None = None
    role: str | None = Field(None, max_length=80)

    @field_validator("email", mode="before")
    @classmethod
    def empty_email_to_none(cls, v):
        if v is None or str(v).strip() == "":
            return None
        return str(v).strip()


class ProjectIn(BaseModel):
    project_name: Name
    category: str
    description: str | None = Field(None, max_length=2000)

    @field_validator("category")
    @classmethod
    def check_category(cls, v: str) -> str:
        return normalize_category_display(v)


class ProjectUpdateIn(BaseModel):
    project_name: Name | None = None
    description: str | None = Field(None, max_length=2000)


class InviteIn(BaseModel):
    email: EmailStr


class TokenIn(BaseModel):
    token: str


class BugIn(BaseModel):
    project_id: int
    summary: Summary
    description: Description = ""


class BugUpdateIn(BaseModel):
    project_id: int | None = None
    summary: Summary | None = None
    description: Description | None = None
