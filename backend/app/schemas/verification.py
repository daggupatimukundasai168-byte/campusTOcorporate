from typing import Literal
from pydantic import BaseModel, EmailStr, Field


class VerificationRequest(BaseModel):
    email: EmailStr
    track: Literal["student", "professional"]


class VerificationConfirm(BaseModel):
    otp: str = Field(..., min_length=6, max_length=6, pattern=r"^\d{6}$")


class VerificationStatusResponse(BaseModel):
    message: str
    is_verified: bool
    verification_badge: str | None = None
    verified_domain: str | None = None
