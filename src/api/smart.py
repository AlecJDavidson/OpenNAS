import logging

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.models.smart import SmartResponse
from src.services.smart_service import get_all_smart_info
from src.services.auth_service import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(get_current_user)])


@router.get("/", response_model=SmartResponse)
async def list_smart_info(db: AsyncSession = Depends(get_db)):
    logger.info("Fetching SMART info for all drives")
    drives = await get_all_smart_info(db)
    logger.debug("Returning SMART info for %d drives", len(drives))
    return SmartResponse(drives=drives)
