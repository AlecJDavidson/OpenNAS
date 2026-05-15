from typing import Optional
from pydantic import BaseModel


class DiskInfo(BaseModel):
    device: str
    mount_point: str
    total_gb: float
    used_gb: float
    free_gb: float
    use_percent: float


class ServiceStatus(BaseModel):
    name: str
    active: bool


class DriveTemp(BaseModel):
    device_path: str
    name: str
    temperature_c: Optional[float] = None


class DriveUsage(BaseModel):
    device_path: str
    name: str
    mount_point: Optional[str] = None
    total_gb: Optional[float] = None
    used_gb: Optional[float] = None
    free_gb: Optional[float] = None
    use_percent: Optional[float] = None


class SystemStatus(BaseModel):
    hostname: str
    kernel: str
    os: str
    uptime_seconds: float
    disks: list[DiskInfo]
    services: list[ServiceStatus]
    drive_temps: list[DriveTemp] = []
    drive_usage: list[DriveUsage] = []
