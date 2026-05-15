from __future__ import annotations
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, Boolean, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pydantic import BaseModel

from src.database import Base


class NfsShare(Base):
    __tablename__ = "nfs_shares"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True)
    path: Mapped[str] = mapped_column(String(1024))
    drive_id: Mapped[int] = mapped_column(Integer, ForeignKey("drives.id"))
    client_spec: Mapped[str] = mapped_column(
        String(512), default="*(rw,sync,no_subtree_check)"
    )
    options: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    drive: Mapped["Drive"] = relationship("Drive", back_populates="nfs_shares")  # type: ignore  # noqa: F821


class NfsShareCreate(BaseModel):
    name: str
    path: str
    drive_id: int
    client_spec: str = "*(rw,sync,no_subtree_check)"
    options: Optional[str] = None
    enabled: bool = True


class NfsShareUpdate(BaseModel):
    name: Optional[str] = None
    path: Optional[str] = None
    client_spec: Optional[str] = None
    options: Optional[str] = None
    enabled: Optional[bool] = None


class NfsShareRead(BaseModel):
    id: int
    name: str
    path: str
    drive_id: int
    client_spec: str
    options: Optional[str] = None
    enabled: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
