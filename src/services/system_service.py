import logging
import os
import re
from typing import Optional

from src.models.system import (
    SystemStatus,
    DiskInfo,
    ServiceStatus,
    DriveTemp,
    DriveUsage,
)
from src.models.smart import SmartDriveInfo
from src.models.drive import Drive
from src.utils.subprocess import run_command
from src.utils.logging import log_exception

logger = logging.getLogger(__name__)


async def get_system_status(
    drives: Optional[list[Drive]] = None,
    smart_infos: Optional[list[SmartDriveInfo]] = None,
) -> SystemStatus:
    logger.debug("Gathering system status")
    try:
        hostname = (await run_command(["hostname"], use_sudo=False))[1]
        kernel = (await run_command(["uname", "-r"], use_sudo=False))[1]
        logger.debug("Hostname=%s kernel=%s", hostname, kernel)
    except RuntimeError:
        log_exception(logger, "Failed to read hostname/kernel")
        raise

    os_release = ""
    if os.path.exists("/etc/os-release"):
        with open("/etc/os-release") as f:
            for line in f:
                if line.startswith("PRETTY_NAME="):
                    os_release = line.split("=", 1)[1].strip().strip('"')
                    break

    uptime_seconds = 0.0
    if os.path.exists("/proc/uptime"):
        with open("/proc/uptime") as f:
            uptime_seconds = float(f.read().split()[0])
    logger.debug("OS=%s uptime=%.0fs", os_release, uptime_seconds)

    disks = await get_disk_info()
    services = await get_service_status()

    drive_temps = _build_drive_temps(smart_infos)
    drive_usage = _build_drive_usage(drives, disks)

    return SystemStatus(
        hostname=hostname,
        kernel=kernel,
        os=os_release,
        uptime_seconds=uptime_seconds,
        disks=disks,
        services=services,
        drive_temps=drive_temps,
        drive_usage=drive_usage,
    )


def _build_drive_temps(smart_infos: Optional[list[SmartDriveInfo]]) -> list[DriveTemp]:
    if not smart_infos:
        return []
    temps = []
    for info in smart_infos:
        temps.append(
            DriveTemp(
                device_path=info.device_path,
                name=info.name,
                temperature_c=info.temperature_c,
            )
        )
    return temps


def _build_drive_usage(
    drives: Optional[list[Drive]],
    disk_infos: list[DiskInfo],
) -> list[DriveUsage]:
    if not drives:
        return []
    usage = []
    for drive in drives:
        if not drive.mount_point:
            usage.append(
                DriveUsage(
                    device_path=drive.device_path,
                    name=drive.name,
                )
            )
            continue
        match = None
        for di in disk_infos:
            if di.mount_point == drive.mount_point:
                match = di
                break
        if match:
            usage.append(
                DriveUsage(
                    device_path=drive.device_path,
                    name=drive.name,
                    mount_point=drive.mount_point,
                    total_gb=match.total_gb,
                    used_gb=match.used_gb,
                    free_gb=match.free_gb,
                    use_percent=match.use_percent,
                )
            )
        else:
            usage.append(
                DriveUsage(
                    device_path=drive.device_path,
                    name=drive.name,
                    mount_point=drive.mount_point,
                )
            )
    return usage


async def get_disk_info() -> list[DiskInfo]:
    logger.debug("Collecting disk usage information")
    try:
        _, stdout, _ = await run_command(
            ["df", "-B1", "--exclude-type=tmpfs", "--exclude-type=devtmpfs"],
            use_sudo=False,
        )
    except RuntimeError:
        log_exception(logger, "Failed to run df for disk info")
        return []

    lines = stdout.strip().split("\n")[1:]
    disks = []
    for line in lines:
        parts = re.split(r"\s+", line)
        if len(parts) >= 6:
            total = int(parts[1])
            used = int(parts[2])
            free = int(parts[3])
            disks.append(
                DiskInfo(
                    device=parts[0],
                    mount_point=parts[5],
                    total_gb=round(total / (1024**3), 2),
                    used_gb=round(used / (1024**3), 2),
                    free_gb=round(free / (1024**3), 2),
                    use_percent=float(parts[4].rstrip("%")),
                )
            )
    logger.debug("Found %d disk mounts", len(disks))
    return disks


async def get_service_status() -> list[ServiceStatus]:
    services_to_check = ["nfs-server", "firewalld", "smb", "nmb"]
    results = []
    logger.debug("Checking service status for %s", services_to_check)
    for svc in services_to_check:
        try:
            code, _, _ = await run_command(
                ["systemctl", "is-active", "--quiet", svc], check=False
            )
            active = code == 0
            results.append(ServiceStatus(name=svc, active=active))
            logger.debug("Service %s: %s", svc, "active" if active else "inactive")
        except RuntimeError:
            logger.warning("Could not determine status for service %s", svc)
            results.append(ServiceStatus(name=svc, active=False))
    logger.info(
        "Service status collected: %d/%d active",
        sum(1 for s in results if s.active),
        len(results),
    )
    return results
