from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field


class PostCreate(BaseModel):
    title: str = Field(min_length=5, max_length=200)
    content: str = Field(min_length=10)
    hub_tag: str = Field(
        default="CampusPlacements",
        pattern="^(CampusPlacements|Tier3ToMNC|BenchLife|ServiceToProduct|SalaryHikes|InterviewPrep)$",
    )
    is_anonymous: bool = True


class PostPublicResponse(BaseModel):
    id: UUID
    title: str
    content: str
    hub_tag: str
    is_anonymous: bool
    image_url: str | None = None
    author_badge: str
    author_identity: str | None = None
    upvote_count: int
    created_at: datetime

    @classmethod
    def from_orm_masked(cls, post) -> "PostPublicResponse":
        role_label = "Verified B.Tech Student" if post.author.role == "student" else "Verified IT Professional"
        badge = f"{role_label} • {post.author.institution_or_company}"

        return cls(
            id=post.id,
            title=post.title,
            content=post.content,
            hub_tag=post.hub_tag,
            is_anonymous=post.is_anonymous,
            image_url=post.image_url,
            author_badge=badge,
            author_identity=None if post.is_anonymous else post.author.email,
            upvote_count=post.upvote_count,
            created_at=post.created_at,
        )