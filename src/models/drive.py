from __future__ import annotations
from datetime import datetime
from typing import Optional
from sqlalchemy import String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pydantic import BaseModel

from src.database import Base


class Drive(Base):
    __tablename__ = "drives"

    id: Mapped[int] = mapped_column(primary_key=True)
    device_path: Mapped[str] = mapped_column(String(255), unique=True)
    mount_point: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    filesystem_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    name: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(32), default="unmounted")
    options: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    nfs_shares: Mapped[list["NfsShare"]] = relationship(  # type: ignore  # noqa: F821
        "NfsShare", back_populates="drive", cascade="all, delete-orphan"
    )


class DriveCreate(BaseModel):
    device_path: str
    name: str
    filesystem_type: Optional[str] = None
    mount_point: Optional[str] = None
    options: Optional[str] = None


class DriveUpdate(BaseModel):
    name: Optional[str] = None
    options: Optional[str] = None


class DriveRead(BaseModel):
    id: int
    device_path: str
    mount_point: Optional[str] = None
    filesystem_type: Optional[str] = None
    name: str
    status: str
    options: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
