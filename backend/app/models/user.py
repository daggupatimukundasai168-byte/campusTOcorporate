import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False, default="student")  # "student" or "professional"
    institution_or_company: Mapped[str] = mapped_column(String(255), nullable=False)

    # Domain + OTP Verification
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verification_badge: Mapped[str | None] = mapped_column(String(30), nullable=True)  # "student" or "professional"
    verified_email: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    verified_domain: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Temporary OTP state (cleared right after confirmation)
    pending_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    pending_badge: Mapped[str | None] = mapped_column(String(30), nullable=True)
    verification_otp: Mapped[str | None] = mapped_column(String(6), nullable=True)
    otp_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

