import logging

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.models.system import SystemStatus
from src.services.system_service import get_system_status
from src.services.drive_service import get_drives
from src.services.smart_service import get_all_smart_info
from src.services.auth_service import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(get_current_user)])


@router.get("/status", response_model=SystemStatus)
async def system_status(db: AsyncSession = Depends(get_db)):
    logger.debug("Fetching system status")
    try:
        drives = await get_drives(db)
        smart_infos = await get_all_smart_info(db)
        status = await get_system_status(drives=drives, smart_infos=smart_infos)
        logger.debug(
            "System status: host=%s disks=%d services=%d drive_temps=%d drive_usage=%d",
            status.hostname,
            len(status.disks),
            len(status.services),
            len(status.drive_temps),
            len(status.drive_usage),
        )
        return status
    except RuntimeError:
        logger.exception("Failed to gather system status")
        raise
