import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse

from src.services.backup_service import create_backup, restore_backup
from src.services.auth_service import get_current_admin

logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(get_current_admin)])


@router.get("/export")
async def export_backup():
    logger.info("Backup export requested")
    try:
        data = await create_backup()
    except RuntimeError as e:
        logger.exception("Failed to create backup")
        raise HTTPException(status_code=500, detail=str(e))

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"open_nas_backup_{timestamp}.tar.gz"

    return StreamingResponse(
        iter([data]),
        media_type="application/gzip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/restore")
async def upload_restore(file: UploadFile = File(...)):
    logger.info("Backup restore requested: %s", file.filename)

    if not file.filename or not file.filename.endswith(".tar.gz"):
        raise HTTPException(
            status_code=400,
            detail="Invalid file format. Expected a .tar.gz file.",
        )

    try:
        contents = await file.read()
    except Exception as e:
        logger.exception("Failed to read uploaded file")
        raise HTTPException(
            status_code=400, detail=f"Failed to read uploaded file: {e}"
        )

    if len(contents) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    try:
        result = await restore_backup(contents)
        return result
    except RuntimeError as e:
        logger.exception("Restore failed")
        raise HTTPException(status_code=400, detail=str(e))
