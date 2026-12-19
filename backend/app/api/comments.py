from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.comment import Comment
from app.models.post import Post
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentTreeResponse
from app.services.moderator import moderator

router = APIRouter(prefix="/api/posts/{post_id}/comments", tags=["Comments"])
def raise_not_found(detail: str) -> None:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


@router.post("", response_model=CommentTreeResponse, status_code=status.HTTP_201_CREATED)
async def create_comment(
    post_id: UUID,
    data: CommentCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    post = await db.scalar(select(Post).where(Post.id == post_id))
    if not post:
        raise_not_found("Post not found")

    if data.parent_id:
        parent = await db.scalar(
            select(Comment).where(Comment.id == data.parent_id, Comment.post_id == post_id)
        )
        if not parent:
            raise_not_found("Parent comment not found on this post")

    # Check comment intent before inserting
    await moderator.verify_safe_content(data.content)

    new_comment = Comment(
        post_id=post_id,
        author_id=current_user.id,
        parent_id=data.parent_id,
        content=data.content,
        is_anonymous=data.is_anonymous,
    )
    db.add(new_comment)
    await db.commit()
    await db.refresh(new_comment)
    return CommentTreeResponse.from_orm_masked(new_comment)


@router.get("", response_model=list[CommentTreeResponse])
async def get_comment_tree(
    post_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    stmt = select(Comment).where(Comment.post_id == post_id).order_by(Comment.created_at.asc())
    rows = (await db.scalars(stmt)).all()

    node_map: dict[UUID, CommentTreeResponse] = {
        c.id: CommentTreeResponse.from_orm_masked(c) for c in rows
    }

    roots: list[CommentTreeResponse] = []
    for c in rows:
        node = node_map[c.id]
        if c.parent_id and c.parent_id in node_map:
            node_map[c.parent_id].replies.append(node)
        else:
            roots.append(node)

    return roots