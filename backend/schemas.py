from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, Field, StringConstraints, model_validator

Username = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^[A-Za-z0-9_.-]{3,30}$")]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Summary = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20000)]
Password = Annotated[str, Field(min_length=8, max_length=128)]
Category = Literal["Firefox", "VS Code"]


class _Confirmed(BaseModel):
    password: Password
    confirm_password: str

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("Password and Confirm Password do not match.")
        return self


class RegisterIn(_Confirmed):
    username: Username
    full_name: Name
    email: EmailStr


class LoginIn(BaseModel):
    username: str = Field(max_length=100)
    password: str = Field(max_length=128)


class ForgotPasswordIn(BaseModel):
    email: EmailStr


class ResetPasswordIn(_Confirmed):
    token: str


class ProfileIn(BaseModel):
    full_name: Name | None = None
    email: EmailStr | None = None
    role: str | None = Field(None, max_length=50)
    about_me: str | None = Field(None, max_length=1000)
    current_password: str | None = None   # required to change the email


class ProjectIn(BaseModel):
    project_name: Name
    category: Category
    description: str | None = Field(None, max_length=2000)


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
    description: Description


class BugUpdateIn(BaseModel):
    project_id: int | None = None
    summary: Summary | None = None
    description: Description | None = None
