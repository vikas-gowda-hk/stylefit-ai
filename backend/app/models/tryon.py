"""Virtual try-on sessions and their generated results."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UuidPk, enum_column
from app.models.catalogue import GarmentArea, Product


class TryOnStatus(enum.StrEnum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

    @property
    def is_final(self) -> bool:
        return self in (TryOnStatus.COMPLETED, TryOnStatus.FAILED)


class TryOnSession(TimestampMixin, Base):
    __tablename__ = "virtual_tryon_sessions"

    id: Mapped[UuidPk]
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    product_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"), index=True)
    garment_area: Mapped[GarmentArea] = mapped_column(enum_column(GarmentArea, "garment_area"))
    status: Mapped[TryOnStatus] = mapped_column(enum_column(TryOnStatus, "tryon_status"), default=TryOnStatus.QUEUED)
    provider: Mapped[str] = mapped_column(String(40))
    photo_key: Mapped[str] = mapped_column(String(255))
    consent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    error_code: Mapped[str | None] = mapped_column(String(60))
    error_message: Mapped[str | None] = mapped_column(String(300))
    is_saved: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)

    product: Mapped[Product | None] = relationship()
    result: Mapped[TryOnResult | None] = relationship(
        back_populates="session", cascade="all, delete-orphan", passive_deletes=True, uselist=False
    )

    __table_args__ = (
        Index("ix_tryon_sessions_user_created", "user_id", "created_at"),
        Index("ix_tryon_sessions_status", "status"),
    )


class TryOnUsage(Base):
    """Anonymous usage record: no user, no photo. It outlives the session, so statistics survive deletion."""

    __tablename__ = "virtual_tryon_usage"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)  # the session's id, deliberately not a foreign key
    product_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"), index=True)
    provider: Mapped[str] = mapped_column(String(40))
    status: Mapped[TryOnStatus] = mapped_column(enum_column(TryOnStatus, "usage_status"), default=TryOnStatus.QUEUED)
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)


class TryOnResult(Base):
    __tablename__ = "virtual_tryon_results"

    id: Mapped[UuidPk]
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("virtual_tryon_sessions.id", ondelete="CASCADE"), unique=True
    )
    image_key: Mapped[str] = mapped_column(String(255))
    model_name: Mapped[str] = mapped_column(String(120))
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    duration_ms: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    session: Mapped[TryOnSession] = relationship(back_populates="result")
