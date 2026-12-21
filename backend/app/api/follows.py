import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.follow import Follow
from app.models.user import User
from app.schemas.follow import FollowStatusResponse
from app.schemas.user import UserPublicResponse

router = APIRouter(prefix="/api/users", tags=["Follows"])


async def _get_follow_counts(db: AsyncSession, user_id: uuid.UUID) -> tuple[int, int]:
    followers_count = await db.scalar(
        select(func.count()).select_from(Follow).where(Follow.following_id == user_id)
    ) or 0
    following_count = await db.scalar(
        select(func.count()).select_from(Follow).where(Follow.follower_id == user_id)
    ) or 0
    return followers_count, following_count


@router.post("/{user_id}/follow", response_model=FollowStatusResponse)
async def follow_user(
    user_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot follow yourself",
        )

    target = await db.get(User, user_id)
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    existing = await db.scalar(
        select(Follow).where(
            Follow.follower_id == current_user.id,
            Follow.following_id == user_id,
        )
    )
    if not existing:
        db.add(Follow(follower_id=current_user.id, following_id=user_id))
        await db.commit()

    followers_count, following_count = await _get_follow_counts(db, user_id)
    return FollowStatusResponse(
        user_id=user_id,
        is_following=True,
        followers_count=followers_count,
        following_count=following_count,
    )


@router.delete("/{user_id}/follow", response_model=FollowStatusResponse)
async def unfollow_user(
    user_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    await db.execute(
        delete(Follow).where(
            Follow.follower_id == current_user.id,
            Follow.following_id == user_id,
        )
    )
    await db.commit()

    followers_count, following_count = await _get_follow_counts(db, user_id)
    return FollowStatusResponse(
        user_id=user_id,
        is_following=False,
        followers_count=followers_count,
        following_count=following_count,
    )


@router.get("/{user_id}/followers", response_model=list[UserPublicResponse])
async def get_followers(
    user_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    stmt = (
        select(User)
        .join(Follow, Follow.follower_id == User.id)
        .where(Follow.following_id == user_id)
        .order_by(Follow.created_at.desc())
    )
    result = await db.scalars(stmt)
    return result.all()


@router.get("/{user_id}/following", response_model=list[UserPublicResponse])
async def get_following(
    user_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    stmt = (
        select(User)
        .join(Follow, Follow.following_id == User.id)
        .where(Follow.follower_id == user_id)
        .order_by(Follow.created_at.desc())
    )
    result = await db.scalars(stmt)
    return result.all()
