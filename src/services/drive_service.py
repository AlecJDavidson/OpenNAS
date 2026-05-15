import datetime
import logging
import os
import re
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.drive import Drive, DriveCreate
from src.utils.subprocess import run_command, write_file
from src.utils.config import settings
from src.utils.logging import log_exception

logger = logging.getLogger(__name__)


async def list_available_devices(existing_paths: set[str] | None = None) -> list[dict]:
    logger.debug("Listing available block devices")
    try:
        _, stdout, _ = await run_command(
            ["lsblk", "-o", "NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT", "-J", "-p"],
            use_sudo=False,
        )
    except RuntimeError:
        log_exception(logger, "Failed to list block devices")
        raise

    import json

    data = json.loads(stdout)
    available = []

    def collect(node: dict):
        dtype = node.get("type")
        fstype = node.get("fstype")
        mount = node.get("mountpoint")

        if dtype == "disk":
            children = node.get("children")
            if children:
                for child in children:
                    collect(child)
            elif fstype and not mount:
                available.append(
                    {
                        "device_path": node["name"],
                        "size": node.get("size", ""),
                        "filesystem_type": fstype or "",
                        "mount_point": mount or "",
                    }
                )
        elif dtype == "part" and fstype and not mount:
            available.append(
                {
                    "device_path": node["name"],
                    "size": node.get("size", ""),
                    "filesystem_type": fstype or "",
                    "mount_point": mount or "",
                }
            )

    for dev in data.get("blockdevices", []):
        collect(dev)

    if existing_paths:
        before = len(available)
        available = [d for d in available if d["device_path"] not in existing_paths]
        logger.debug(
            "Filtered %d devices by existing paths: %d remain", before, len(available)
        )

    logger.info("Found %d available devices", len(available))
    return available


async def get_disk_usage(path: str) -> dict:
    logger.debug("Getting disk usage for %s", path)
    _, stdout, _ = await run_command(["df", "-B1", path], use_sudo=False)
    lines = stdout.strip().split("\n")
    if len(lines) < 2:
        raise RuntimeError(f"Could not get disk usage for {path}")
    parts = re.split(r"\s+", lines[1])
    if len(parts) < 6:
        raise RuntimeError(f"Unexpected df output for {path}: {lines[1]}")
    usage = {
        "total_bytes": int(parts[1]),
        "used_bytes": int(parts[2]),
        "free_bytes": int(parts[3]),
        "use_percent": parts[4].rstrip("%"),
    }
    logger.debug("Disk usage for %s: %s", path, usage)
    return usage


async def mount_drive(drive: Drive) -> Drive:
    logger.info("Mounting drive %s (%s)", drive.name, drive.device_path)
    mount_point = drive.mount_point or os.path.join(settings.mount_base_dir, drive.name)
    logger.debug("Mount point: %s", mount_point)
    await run_command(["mkdir", "-p", mount_point], check=False)
    cmd = ["mount"]
    if drive.filesystem_type:
        cmd.extend(["-t", drive.filesystem_type])
    cmd.extend([drive.device_path, mount_point])
    try:
        await run_command(cmd)
    except RuntimeError:
        log_exception(
            logger, "Failed to mount %s at %s", drive.device_path, mount_point
        )
        raise
    drive.mount_point = mount_point
    drive.status = "mounted"
    logger.info("Drive %s mounted at %s", drive.device_path, mount_point)
    return drive


async def unmount_drive(drive: Drive) -> Drive:
    logger.info("Unmounting drive %s (%s)", drive.name, drive.device_path)
    if drive.mount_point:
        try:
            await run_command(["umount", drive.mount_point])
        except RuntimeError:
            log_exception(logger, "Failed to unmount %s", drive.mount_point)
            raise
    drive.status = "unmounted"
    drive.mount_point = None
    logger.info("Drive %s unmounted", drive.device_path)
    return drive


FSTAB_PATH = "/etc/fstab"


async def backup_fstab() -> None:
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"{FSTAB_PATH}.bak.{timestamp}"
    logger.info("Backing up %s to %s", FSTAB_PATH, backup_path)
    await run_command(["cp", FSTAB_PATH, backup_path], check=False)


async def add_fstab_entry(drive: Drive) -> None:
    if not drive.mount_point:
        logger.warning("No mount point for %s, skipping fstab entry", drive.device_path)
        return
    await backup_fstab()
    await remove_fstab_entry(drive)
    fs_type = drive.filesystem_type or "auto"
    opts = drive.options or "defaults,nofail"
    entry = f"{drive.device_path} {drive.mount_point} {fs_type} {opts} 0 2\n"
    logger.info("Adding fstab entry: %s", entry.strip())
    await write_file(FSTAB_PATH, entry, append=True)
    logger.debug("fstab entry added for %s", drive.device_path)


async def remove_fstab_entry(drive: Drive) -> None:
    logger.info("Removing fstab entry for %s", drive.device_path)
    await backup_fstab()
    await run_command(
        ["sed", "-i", f"\\|{drive.device_path}|d", FSTAB_PATH],
        check=False,
    )
    logger.debug("fstab entry removed for %s", drive.device_path)


async def get_drive_by_device(db: AsyncSession, device_path: str) -> Optional[Drive]:
    logger.debug("Looking up drive by device: %s", device_path)
    result = await db.execute(select(Drive).where(Drive.device_path == device_path))
    drive = result.scalar_one_or_none()
    logger.debug("Drive lookup %s: %s", device_path, "found" if drive else "not found")
    return drive


async def create_drive(db: AsyncSession, data: DriveCreate) -> Drive:
    logger.info("Creating drive: name=%s device=%s", data.name, data.device_path)
    existing = await get_drive_by_device(db, data.device_path)
    if existing:
        logger.warning(
            "Drive %s already exists (id=%s), rejecting duplicate",
            data.device_path,
            existing.id,
        )
        raise RuntimeError(
            f"Drive {data.device_path} already exists (id={existing.id})"
        )
    drive = Drive(
        device_path=data.device_path,
        name=data.name,
        filesystem_type=data.filesystem_type,
        mount_point=data.mount_point,
        options=data.options,
        status="unmounted",
    )
    db.add(drive)
    await db.commit()
    await db.refresh(drive)
    logger.info("Drive created: %s (id=%s)", drive.name, drive.id)
    return drive


async def get_drives(db: AsyncSession) -> list[Drive]:
    logger.debug("Fetching all drives")
    result = await db.execute(select(Drive).order_by(Drive.id))
    drives = list(result.scalars().all())
    logger.debug("Found %d drives", len(drives))
    return drives


async def get_drive(db: AsyncSession, drive_id: int) -> Optional[Drive]:
    logger.debug("Fetching drive id=%s", drive_id)
    result = await db.execute(select(Drive).where(Drive.id == drive_id))
    drive = result.scalar_one_or_none()
    if drive:
        logger.debug("Found drive: %s (device=%s)", drive.name, drive.device_path)
    else:
        logger.debug("Drive id=%s not found", drive_id)
    return drive


def read_proc_mounts() -> set[str]:
    mounted: set[str] = set()
    try:
        with open("/proc/mounts") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2:
                    mounted.add(parts[0])
        logger.debug("Read %d mounted devices from /proc/mounts", len(mounted))
    except OSError as e:
        logger.warning("Could not read /proc/mounts: %s", e)
    return mounted


async def recover_drives(db: AsyncSession) -> None:
    logger.info("Starting drive recovery")
    mounted_devices = read_proc_mounts()
    drives = await get_drives(db)
    recovery_count = 0
    for drive in drives:
        if drive.status == "mounted" and drive.device_path not in mounted_devices:
            logger.warning(
                "Drive %s (%s) marked mounted but not in /proc/mounts; attempting remount",
                drive.name,
                drive.device_path,
            )
            try:
                mount_point = drive.mount_point or os.path.join(
                    settings.mount_base_dir, drive.name
                )
                await run_command(["mkdir", "-p", mount_point], check=False)
                cmd = ["mount"]
                if drive.filesystem_type:
                    cmd.extend(["-t", drive.filesystem_type])
                cmd.extend([drive.device_path, mount_point])
                await run_command(cmd)
                drive.mount_point = mount_point
                drive.status = "mounted"
                await add_fstab_entry(drive)
                recovery_count += 1
                logger.info("Remounted %s at %s", drive.device_path, mount_point)
            except RuntimeError as e:
                logger.error("Failed to remount %s: %s", drive.device_path, e)
                drive.status = "unmounted"
                drive.mount_point = None
    await db.commit()
    logger.info("Drive recovery complete: %d drives remounted", recovery_count)
