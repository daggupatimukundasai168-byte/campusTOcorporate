import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.post import Post
from app.models.user import User
from app.schemas.post import PostCreate, PostPublicResponse
from app.services.image_moderator import image_moderator
from app.services.moderator import moderator

router = APIRouter(prefix="/api/posts", tags=["Posts"])

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


@router.post("", response_model=PostPublicResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    data: PostCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    # Check post title + content intent before saving to PostgreSQL
    await moderator.verify_safe_content(f"{data.title}. {data.content}")

    new_post = Post(
        author_id=current_user.id,
        is_anonymous=data.is_anonymous,
        title=data.title,
        content=data.content,
        hub_tag=data.hub_tag,
    )
    db.add(new_post)
    await db.commit()
    await db.refresh(new_post, attribute_names=["author"])
    return PostPublicResponse.from_orm_masked(new_post)


@router.get("", response_model=list[PostPublicResponse])
async def get_posts(
    db: Annotated[AsyncSession, Depends(get_db)],
    hub_tag: Annotated[str | None, Query(description="Filter by hub tag")] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    stmt = (
        select(Post)
        .options(selectinload(Post.author))
        .order_by(Post.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    if hub_tag:
        stmt = stmt.where(Post.hub_tag == hub_tag)

    result = await db.scalars(stmt)
    posts = result.all()
    return [PostPublicResponse.from_orm_masked(p) for p in posts]


@router.post("/{post_id}/image", response_model=PostPublicResponse)
async def upload_post_image(
    post_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    file: Annotated[UploadFile, File()],
):
    # 1. Confirm post exists and belongs to the logged-in user
    result = await db.execute(
        select(Post)
        .options(selectinload(Post.author))
        .where(Post.id == post_id)
    )
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )
    if post.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only attach images to your own posts",
        )

    # 2. Validate file type and size
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only JPEG, PNG, and WebP images are allowed",
        )

    image_bytes = await file.read()
    if len(image_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image size must be 5 MB or less",
        )

    # 3. Run NSFW moderation before saving anything to disk
    is_safe, reason = await image_moderator.check_image(image_bytes)
    if not is_safe:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=reason,
        )

    # 4. Save file safely with a random UUID filename
    ext = Path(file.filename or "image.jpg").suffix.lower() or ".jpg"
    filename = f"{uuid.uuid4()}{ext}"
    (UPLOAD_DIR / filename).write_bytes(image_bytes)

    # 5. Update DB and return masked response
    post.image_url = f"/uploads/{filename}"
    await db.commit()
    await db.refresh(post, attribute_names=["author"])

    return PostPublicResponse.from_orm_masked(post)
