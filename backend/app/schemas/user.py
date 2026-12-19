import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field

class UserPrivateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    role: str
    institution_or_company: str
    created_at: datetime

class UserPublicResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role: str
    institution_or_company: str
    created_at: datetime

class UserUpdate(BaseModel):
    institution_or_company: str | None = Field(default=None, min_length=2, max_length=100)
