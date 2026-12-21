import uuid
from pydantic import BaseModel


class FollowStatusResponse(BaseModel):
    user_id: uuid.UUID
    is_following: bool
    followers_count: int
    following_count: int
