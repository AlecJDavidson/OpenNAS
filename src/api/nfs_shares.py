import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.models.nfs_share import NfsShareCreate, NfsShareRead, NfsShareUpdate
from src.services import nfs_service
from src.services.auth_service import get_current_user, get_current_admin

logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(get_current_user)])


@router.get("/", response_model=list[NfsShareRead])
async def list_nfs_shares(db: AsyncSession = Depends(get_db)):
    logger.debug("Listing all NFS shares")
    shares = await nfs_service.get_nfs_shares(db)
    logger.debug("Returning %d NFS shares", len(shares))
    return shares


@router.get("/{share_id}", response_model=NfsShareRead)
async def get_nfs_share(share_id: int, db: AsyncSession = Depends(get_db)):
    logger.debug("Fetching NFS share id=%s", share_id)
    share = await nfs_service.get_nfs_share(db, share_id)
    if not share:
        logger.warning("NFS share id=%s not found", share_id)
        raise HTTPException(status_code=404, detail="NFS share not found")
    return share


@router.post("/", response_model=NfsShareRead, status_code=201)
async def create_nfs_share(
    data: NfsShareCreate,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    logger.info(
        "Creating NFS share: name=%s path=%s client=%s",
        data.name,
        data.path,
        data.client_spec,
    )
    try:
        return await nfs_service.create_nfs_share(db, data)
    except RuntimeError as e:
        logger.exception("Failed to create NFS share %s", data.name)
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/{share_id}", response_model=NfsShareRead)
async def update_nfs_share(
    share_id: int,
    data: NfsShareUpdate,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    logger.info("Updating NFS share id=%s", share_id)
    share = await nfs_service.get_nfs_share(db, share_id)
    if not share:
        logger.warning("Update failed: NFS share id=%s not found", share_id)
        raise HTTPException(status_code=404, detail="NFS share not found")
    if data.name is not None:
        logger.debug("Share %s: name -> %s", share_id, data.name)
        share.name = data.name
    if data.path is not None:
        logger.debug("Share %s: path -> %s", share_id, data.path)
        share.path = data.path
    if data.client_spec is not None:
        logger.debug("Share %s: client_spec -> %s", share_id, data.client_spec)
        share.client_spec = data.client_spec
    if data.options is not None:
        logger.debug("Share %s: options -> %s", share_id, data.options)
        share.options = data.options
    if data.enabled is not None:
        logger.info("Share %s: enabled -> %s", share_id, data.enabled)
        share.enabled = data.enabled
    await db.commit()
    await db.refresh(share)
    try:
        await nfs_service.sync_nfs_shares(db)
    except RuntimeError as e:
        logger.exception("Failed to sync NFS shares after update")
        raise HTTPException(status_code=500, detail=str(e))
    logger.info("NFS share %s updated", share.name)
    return share


@router.post("/refresh", status_code=200)
async def refresh_nfs_shares(
    db: AsyncSession = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    logger.info("Manual refresh of NFS shares requested")
    try:
        await nfs_service.sync_nfs_shares(db)
        return {"status": "ok", "message": "NFS shares refreshed"}
    except RuntimeError as e:
        logger.exception("Failed to refresh NFS shares")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{share_id}", status_code=204)
async def delete_nfs_share(
    share_id: int,
    db: AsyncSession = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    logger.info("Deleting NFS share id=%s", share_id)
    share = await nfs_service.get_nfs_share(db, share_id)
    if not share:
        logger.warning("Delete failed: NFS share id=%s not found", share_id)
        raise HTTPException(status_code=404, detail="NFS share not found")
    try:
        await nfs_service.delete_nfs_share(db, share)
    except RuntimeError as e:
        logger.exception("Failed to delete NFS share id=%s", share_id)
        raise HTTPException(status_code=500, detail=str(e))
