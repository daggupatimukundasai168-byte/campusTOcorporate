from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.post import Post
from app.models.user import User
from app.models.vote import Vote

router = APIRouter(prefix="/api/posts/{post_id}/vote", tags=["Votes"])


@router.post("", responses={404: {"description": "Post not found"}})
async def toggle_vote(
    post_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    post = await db.scalar(select(Post).where(Post.id == post_id))
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    existing_vote = await db.scalar(
        select(Vote).where(Vote.post_id == post_id, Vote.user_id == current_user.id)
    )

    if existing_vote:
        # Remove vote & atomically decrement count in SQL
        await db.execute(
            delete(Vote).where(Vote.post_id == post_id, Vote.user_id == current_user.id)
        )
        await db.execute(
            update(Post).where(Post.id == post_id).values(upvote_count=Post.upvote_count - 1)
        )
        action = "unvoted"
    else:
        # Add vote & atomically increment count in SQL
        db.add(Vote(user_id=current_user.id, post_id=post_id))
        await db.execute(
            update(Post).where(Post.id == post_id).values(upvote_count=Post.upvote_count + 1)
        )
        action = "upvoted"

    await db.commit()
    updated_count = await db.scalar(select(Post.upvote_count).where(Post.id == post_id))
    return {"post_id": str(post_id), "action": action, "upvote_count": updated_count}