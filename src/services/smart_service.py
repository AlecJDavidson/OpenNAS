import json
import logging
import re
import shutil

from sqlalchemy.ext.asyncio import AsyncSession

from src.models.smart import SmartDriveInfo
from src.services.drive_service import get_drives
from src.utils.subprocess import run_command
from src.utils.logging import log_exception

logger = logging.getLogger(__name__)

_SMARTCTL = "smartctl"
_NVME_PART_RE = re.compile(r"(/dev/nvme\d+n\d+)p\d+$")
_SATA_PART_RE = re.compile(r"(/dev/[a-z]+)\d+$")


def _smartctl_available() -> bool:
    return shutil.which(_SMARTCTL) is not None


def _parent_disk(device_path: str) -> str:
    """Strip partition number to get the parent disk for smartctl."""
    for pattern in (_NVME_PART_RE, _SATA_PART_RE):
        m = pattern.match(device_path)
        if m:
            return m.group(1)
    return device_path


def _get_attr_table(data: dict) -> list:
    """Get ATA attribute table, checking both root and nested locations."""
    table = data.get("ata_smart_attributes", {}).get("table", [])
    if not table:
        ata = data.get("ata_smart_data", {})
        table = ata.get("ata_smart_attributes", {}).get("table", [])
    return table


def _get_health_status(data: dict) -> str | None:
    """Check smart_status at root level and nested inside ata_smart_data."""
    for source in (data, data.get("ata_smart_data", {})):
        status = source.get("smart_status")
        if isinstance(status, dict):
            if "passed" in status:
                return "PASSED" if status["passed"] else "FAILED"
            if "status" in status:
                return status["status"]
    return None


async def get_smart_info(device_path: str, name: str) -> SmartDriveInfo:
    if not _smartctl_available():
        return SmartDriveInfo(
            device_path=device_path,
            name=name,
            error="smartctl not installed",
        )

    disk = _parent_disk(device_path)
    logger.debug("Querying SMART data for %s (parent disk: %s)", device_path, disk)
    try:
        _, stdout, _ = await run_command(
            [_SMARTCTL, "--json", "-a", disk],
            use_sudo=True,
            check=False,
            timeout=30,
        )
    except RuntimeError as e:
        logger.warning("Failed to run smartctl for %s: %s", disk, e)
        return SmartDriveInfo(
            device_path=device_path,
            name=name,
            error=str(e),
        )

    if not stdout:
        return SmartDriveInfo(
            device_path=device_path,
            name=name,
            error="No output from smartctl",
        )

    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        log_exception(logger, "Failed to parse smartctl JSON for %s", disk)
        return SmartDriveInfo(
            device_path=device_path,
            name=name,
            error="Failed to parse smartctl output",
        )

    model = data.get("model_name")
    serial = data.get("serial_number")
    firmware = data.get("firmware_version")

    smart_status = _get_health_status(data)

    temperature = None
    temp_data = data.get("temperature")
    if isinstance(temp_data, dict) and "current" in temp_data:
        temperature = float(temp_data["current"])

    if temperature is None:
        attrs = _get_attr_table(data)
        for attr in attrs:
            if attr.get("name") == "Temperature_Celsius":
                raw = attr.get("raw", {}).get("value")
                if raw is not None:
                    temperature = float(raw)
                break

    power_on_hours = None
    attrs = _get_attr_table(data)
    for attr in attrs:
        if attr.get("name") == "Power_On_Hours":
            raw = attr.get("raw", {}).get("value")
            if raw is not None:
                power_on_hours = float(raw)
            break

    logger.debug(
        "SMART data for %s: model=%s health=%s temp=%s",
        device_path,
        model,
        smart_status,
        temperature,
    )

    return SmartDriveInfo(
        device_path=device_path,
        name=name,
        model=model,
        serial=serial,
        firmware=firmware,
        health_status=smart_status,
        temperature_c=temperature,
        power_on_hours=power_on_hours,
    )


async def get_all_smart_info(db: AsyncSession) -> list[SmartDriveInfo]:
    logger.info("Gathering SMART info for all configured drives")
    drives = await get_drives(db)
    if not drives:
        logger.debug("No drives configured, skipping SMART query")
        return []

    results = []
    for drive in drives:
        info = await get_smart_info(drive.device_path, drive.name)
        results.append(info)

    logger.info(
        "SMART data collected for %d/%d drives",
        sum(1 for r in results if not r.error),
        len(results),
    )
    return results
