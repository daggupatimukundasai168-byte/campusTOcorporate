from typing import Annotated
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.verification import (
    VerificationConfirm,
    VerificationRequest,
    VerificationStatusResponse,
)
from app.services.verification import (
    generate_otp,
    send_otp_email,
    validate_verification_domain,
)

router = APIRouter(prefix="/api/verification", tags=["Verification"])


@router.post(
    "/request",
    status_code=status.HTTP_200_OK,
    responses={
        400: {
            "description": "Invalid verification email or domain rules.",
        },
        409: {
            "description": "This email is already verified by another account.",
        },
    },
)
async def request_verification(
    payload: VerificationRequest,
    background_tasks: BackgroundTasks,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
   
):
    email = payload.email.lower()

    # 1. Check domain rules + DNS MX record
    is_valid, result = validate_verification_domain(email, payload.track)
    if not is_valid:
        raise HTTPException(status_code=400, detail=result)

    # 2. Prevent reusing an already verified work/college email on another account
    existing = await db.execute(select(User).where(User.verified_email == email))
    owner = existing.scalar_one_or_none()
    if owner and owner.id != current_user.id:
        raise HTTPException(
            status_code=409,
            detail="This email is already verified by another account.",
        )

    # 3. Generate OTP and store pending state
    otp = generate_otp()
    current_user.pending_email = email
    current_user.pending_badge = payload.track
    current_user.verification_otp = otp
    current_user.otp_expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)

    await db.commit()

    # 4. Dispatch OTP in the background
    background_tasks.add_task(send_otp_email, email, otp, payload.track)

    return {"message": f"Verification OTP sent to {email}. Valid for 10 minutes."}


@router.post(
    "/confirm",
    response_model=VerificationStatusResponse,
    responses={
        400: {
            "description": "No pending verification request, expired OTP, or invalid OTP.",
        }
    },
)
async def confirm_verification(
    payload: VerificationConfirm,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    if not current_user.verification_otp or not current_user.otp_expires_at:
        raise HTTPException(status_code=400, detail="No pending verification request found.")

    if datetime.now(timezone.utc) > current_user.otp_expires_at:
        raise HTTPException(status_code=400, detail="OTP has expired. Please request a new one.")

    if payload.otp != current_user.verification_otp:
        raise HTTPException(status_code=400, detail="Invalid OTP.")

    # Promote pending fields to verified status
    verified_email = current_user.pending_email
    current_user.is_verified = True
    current_user.verification_badge = current_user.pending_badge
    current_user.verified_email = verified_email
    current_user.verified_domain = verified_email.split("@")[-1]

    # Clear temporary OTP fields
    current_user.pending_email = None
    current_user.pending_badge = None
    current_user.verification_otp = None
    current_user.otp_expires_at = None

    await db.commit()

    return VerificationStatusResponse(
        message="Account verified successfully.",
        is_verified=current_user.is_verified,
        verification_badge=current_user.verification_badge,
        verified_domain=current_user.verified_domain,
    )
