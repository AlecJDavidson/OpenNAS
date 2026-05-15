from typing import Optional
from pydantic import BaseModel


class SmartDriveInfo(BaseModel):
    device_path: str
    name: str
    model: Optional[str] = None
    serial: Optional[str] = None
    firmware: Optional[str] = None
    health_status: Optional[str] = None
    temperature_c: Optional[float] = None
    power_on_hours: Optional[float] = None
    error: Optional[str] = None


class SmartResponse(BaseModel):
    drives: list[SmartDriveInfo]
