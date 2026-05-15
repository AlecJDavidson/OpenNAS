import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.models.drive import DriveCreate, DriveRead, DriveUpdate
from src.services import drive_service
from src.services.auth_service import get_current_user, get_current_admin

logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(get_current_user)])


@router.get("/", response_model=list[DriveRead])
async def list_drives(db: AsyncSession = Depends(get_db)):
    logger.debug("Listing all drives")
    drives = await drive_service.get_drives(db)
    logger.debug("Returning %d drives", len(drives))
    return drives


@router.get("/available")
async def list_available(db: AsyncSession = Depends(get_db)):
    logger.info("Listing available devices")
    try:
        existing = await drive_service.get_drives(db)
        existing_paths = {d.device_path for d in existing}
        devices = await drive_service.list_available_devices(existing_paths)
        return {"devices": devices}
    except RuntimeError as e:
        logger.exception("Failed to list available devices")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{drive_id}", response_model=DriveRead)
async def get_drive(drive_id: int, db: AsyncSession = Depends(get_db)):
    logger.debug("Fetching drive id=%s", drive_id)
    drive = await drive_service.get_drive(db, drive_id)
    if not drive:
        logger.warning("Drive id=%s not found", drive_id)
        raise HTTPException(status_code=404, detail="Drive not found")
    return drive


@router.post("/", response_model=DriveRead, status_code=201)
async def create_drive(
    data: DriveCreate,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    logger.info("Creating drive: name=%s device=%s", data.name, data.device_path)
    try:
        return await drive_service.create_drive(db, data)
    except RuntimeError as e:
        logger.exception("Failed to create drive %s", data.name)
        raise HTTPException(status_code=409, detail=str(e))


@router.post("/{drive_id}/mount", response_model=DriveRead)
async def mount_drive(
    drive_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    req_id = getattr(request.state, "request_id", "?")
    logger.info("[%s] Mounting drive id=%s", req_id, drive_id)
    drive = await drive_service.get_drive(db, drive_id)
    if not drive:
        logger.warning("Mount failed: drive id=%s not found", drive_id)
        raise HTTPException(status_code=404, detail="Drive not found")
    if drive.status == "mounted":
        logger.warning("Mount failed: drive %s already mounted", drive.device_path)
        raise HTTPException(status_code=400, detail="Drive already mounted")
    try:
        drive = await drive_service.mount_drive(drive)
        await drive_service.add_fstab_entry(drive)
        await db.commit()
        await db.refresh(drive)
        logger.info("Drive %s mounted successfully", drive.device_path)
        return drive
    except RuntimeError as e:
        logger.exception("Failed to mount drive %s", drive.device_path)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{drive_id}/unmount", response_model=DriveRead)
async def unmount_drive(
    drive_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    req_id = getattr(request.state, "request_id", "?")
    logger.info("[%s] Unmounting drive id=%s", req_id, drive_id)
    drive = await drive_service.get_drive(db, drive_id)
    if not drive:
        logger.warning("Unmount failed: drive id=%s not found", drive_id)
        raise HTTPException(status_code=404, detail="Drive not found")
    if drive.status != "mounted":
        logger.warning("Unmount failed: drive %s not mounted", drive.device_path)
        raise HTTPException(status_code=400, detail="Drive not mounted")
    try:
        drive = await drive_service.unmount_drive(drive)
        await drive_service.remove_fstab_entry(drive)
        await db.commit()
        await db.refresh(drive)
        logger.info("Drive %s unmounted successfully", drive.device_path)
        return drive
    except RuntimeError as e:
        logger.exception("Failed to unmount drive %s", drive.device_path)
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/{drive_id}", response_model=DriveRead)
async def update_drive(
    drive_id: int,
    data: DriveUpdate,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    logger.info("Updating drive id=%s", drive_id)
    drive = await drive_service.get_drive(db, drive_id)
    if not drive:
        logger.warning("Update failed: drive id=%s not found", drive_id)
        raise HTTPException(status_code=404, detail="Drive not found")
    if data.name is not None:
        logger.debug("Drive %s: name %s -> %s", drive_id, drive.name, data.name)
        drive.name = data.name
    if data.options is not None:
        logger.debug(
            "Drive %s: options %s -> %s", drive_id, drive.options, data.options
        )
        drive.options = data.options
    await db.commit()
    await db.refresh(drive)
    logger.info("Drive %s updated", drive_id)
    return drive


@router.delete("/{drive_id}", status_code=204)
async def delete_drive(
    drive_id: int,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    logger.info("Deleting drive id=%s", drive_id)
    drive = await drive_service.get_drive(db, drive_id)
    if not drive:
        logger.warning("Delete failed: drive id=%s not found", drive_id)
        raise HTTPException(status_code=404, detail="Drive not found")
    if drive.status == "mounted":
        logger.info("Unmounting drive %s before deletion", drive.device_path)
        try:
            await drive_service.unmount_drive(drive)
            await drive_service.remove_fstab_entry(drive)
        except RuntimeError:
            logger.exception("Failed to unmount %s during deletion", drive.device_path)
    await db.delete(drive)
    await db.commit()
    logger.info("Drive %s (id=%s) deleted", drive.name, drive_id)
