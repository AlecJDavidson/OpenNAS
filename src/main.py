import logging
import os
import sys
import time
import uuid
from contextlib import asynccontextmanager

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from fastapi import FastAPI, HTTPException, Request  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse  # noqa: E402

from src.database import init_db, async_session  # noqa: E402
from src.services.auth_service import create_first_user, has_users  # noqa: E402
from src.services.drive_service import recover_drives  # noqa: E402
from src.services.nfs_service import sync_nfs_shares  # noqa: E402
from src.api.drives import router as drives_router  # noqa: E402
from src.api.nfs_shares import router as nfs_shares_router  # noqa: E402
from src.api.system import router as system_router  # noqa: E402
from src.api.auth import router as auth_router  # noqa: E402
from src.api.users import router as users_router  # noqa: E402
from src.api.smart import router as smart_router  # noqa: E402
from src.api.backup import router as backup_router  # noqa: E402
from src.utils.logging import setup_logging  # noqa: E402

setup_logging()
logger = logging.getLogger(__name__)

FRONTEND_DIST = os.path.join(PROJECT_ROOT, "frontend", "dist")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting open_nas...")
    await init_db()
    async with async_session() as db:
        if not await has_users(db):
            user = await create_first_user(db)
            logger.info(
                "Created default admin user: %s / %s",
                user.username,
                "admin",
            )

        await recover_drives(db)
        await sync_nfs_shares(db)
        logger.info("Startup recovery complete")
    yield
    logger.info("Shutting down open_nas...")


app = FastAPI(title="open_nas", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = uuid.uuid4().hex[:12]
    request.state.request_id = request_id
    method = request.method
    path = request.url.path
    client = request.client.host if request.client else "unknown"
    logger.info("[%s] >>> %s %s from %s", request_id, method, path, client)
    start = time.time()
    try:
        response = await call_next(request)
    except Exception:
        elapsed = time.time() - start
        logger.exception(
            "[%s] Unhandled exception processing %s %s (%.3fs)",
            request_id,
            method,
            path,
            elapsed,
        )
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )
    elapsed = time.time() - start
    logger.info(
        "[%s] <<< %s %s -> %s (%.3fs)",
        request_id,
        method,
        path,
        response.status_code,
        elapsed,
    )
    return response


app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
app.include_router(users_router, prefix="/api/users", tags=["users"])
app.include_router(drives_router, prefix="/api/drives", tags=["drives"])
app.include_router(nfs_shares_router, prefix="/api/shares/nfs", tags=["nfs-shares"])
app.include_router(system_router, prefix="/api/system", tags=["system"])
app.include_router(smart_router, prefix="/api/smart", tags=["smart"])
app.include_router(backup_router, prefix="/api/backup", tags=["backup"])


assets_dir = os.path.join(FRONTEND_DIST, "assets")
if os.path.isdir(assets_dir):
    app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")
else:
    logger.warning("Frontend build not found at %s", FRONTEND_DIST)


@app.get("/")
@app.get("/{full_path:path}")
async def serve_frontend(full_path: str = ""):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404)
    index = os.path.join(FRONTEND_DIST, "index.html")
    if not os.path.isfile(index):
        raise HTTPException(status_code=404)
    return FileResponse(index)


def main():
    import uvicorn

    uvicorn.run("src.main:app", host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
