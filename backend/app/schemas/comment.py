from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field


class CommentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    parent_id: UUID | None = None
    is_anonymous: bool = True


class CommentTreeResponse(BaseModel):
    id: UUID
    post_id: UUID
    parent_id: UUID | None
    content: str
    is_anonymous: bool
    author_badge: str
    author_identity: str | None = None
    created_at: datetime
    replies: list["CommentTreeResponse"] = []

    @classmethod
    def from_orm_masked(cls, comment) -> "CommentTreeResponse":
        role_label = "Verified B.Tech Student" if comment.author.role == "student" else "Verified IT Professional"
        badge = f"{role_label} • {comment.author.institution_or_company}"
        identity = None if comment.is_anonymous else comment.author.email.split("@")[0]

        return cls(
            id=comment.id,
            post_id=comment.post_id,
            parent_id=comment.parent_id,
            content=comment.content,
            is_anonymous=comment.is_anonymous,
            author_badge=badge,
            author_identity=identity,
            created_at=comment.created_at,
            replies=[],
        )