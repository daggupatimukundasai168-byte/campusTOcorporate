import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.post import Post
from app.models.user import User
from app.schemas.post import PostPublicResponse
from app.schemas.user import UserPrivateResponse, UserPublicResponse, UserUpdate

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get("/me", response_model=UserPrivateResponse)
async def get_my_profile(
    current_user: Annotated[User, Depends(get_current_user)],
):
    return current_user


@router.get("/me/posts", response_model=list[PostPublicResponse])
async def get_my_posts(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    result = await db.execute(
        select(Post)
        .options(selectinload(Post.author))
        .where(Post.author_id == current_user.id)
        .order_by(Post.created_at.desc())
    )
    posts = result.scalars().all()
    return [PostPublicResponse.from_orm_masked(p) for p in posts]


@router.patch("/me", response_model=UserPrivateResponse)
async def update_my_profile(
    user_update: UserUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    if user_update.institution_or_company is not None:
        current_user.institution_or_company = user_update.institution_or_company

    await db.commit()
    await db.refresh(current_user)
    return current_user


@router.get("/{user_id}", response_model=UserPublicResponse)
async def get_public_profile(
    user_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user


@router.get("/{user_id}/posts", response_model=list[PostPublicResponse])
async def get_user_public_posts(
    user_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(
        select(Post)
        .options(selectinload(Post.author))
        .where(Post.author_id == user_id, Post.is_anonymous.is_(False))
        .order_by(Post.created_at.desc())
    )
    posts = result.scalars().all()
    return [PostPublicResponse.from_orm_masked(p) for p in posts]
