import logging
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.nfs_share import NfsShare, NfsShareCreate
from src.utils.subprocess import run_command, write_file
from src.utils.config import settings
from src.utils.logging import log_exception

logger = logging.getLogger(__name__)


async def write_exports(shares: list[NfsShare]) -> None:
    lines = []
    for share in shares:
        if share.enabled:
            lines.append(f"{share.path} {share.client_spec}")
    content = "\n".join(lines) + "\n" if lines else ""
    logger.info("Writing /etc/exports with %d enabled shares", len(lines))
    logger.debug("Exports content:\n%s", content)
    await write_file(settings.nfs_exports_path, content)


async def apply_exports() -> None:
    logger.info("Applying NFS exports (exportfs -ra)")
    try:
        await run_command(["exportfs", "-ra"])
        logger.info("NFS exports applied successfully")
    except RuntimeError:
        log_exception(logger, "Failed to apply NFS exports")
        raise


async def set_selinux_context(path: str) -> None:
    logger.info("Setting SELinux context nfs_t on %s", path)
    try:
        await run_command(
            ["semanage", "fcontext", "-a", "-t", "nfs_t", f"{path}(/.*)?"],
            check=False,
        )
    except RuntimeError as e:
        logger.warning("semanage fcontext failed (may already exist): %s", e)
    await run_command(["restorecon", "-R", path])
    logger.debug("SELinux context applied to %s", path)


async def configure_firewall() -> None:
    services = ["nfs", "nfs3", "nfs4", "mountd", "rpc-bind"]
    zone = settings.firewall_zone
    logger.info("Configuring firewall for NFS services in zone %s", zone)
    for svc in services:
        try:
            await run_command(
                ["firewall-cmd", "--permanent", "--add-service", svc, "--zone", zone],
                check=False,
            )
            logger.debug("Added service %s to zone %s", svc, zone)
        except RuntimeError as e:
            logger.warning("Failed to add firewall service %s: %s", svc, e)
    try:
        await run_command(["firewall-cmd", "--reload"], check=False)
        logger.info("Firewall reloaded")
    except RuntimeError as e:
        logger.warning("Firewall reload failed: %s", e)


async def ensure_share_path(path: str) -> None:
    logger.info("Ensuring share path %s exists", path)
    await run_command(["mkdir", "-p", path], check=False)
    await run_command(["chmod", "755", path], check=False)
    await run_command(["chown", "nobody:nobody", path], check=False)
    logger.debug("Share path %s ready", path)


async def create_nfs_share(db: AsyncSession, data: NfsShareCreate) -> NfsShare:
    logger.info(
        "Creating NFS share: name=%s path=%s client=%s",
        data.name,
        data.path,
        data.client_spec,
    )
    share = NfsShare(
        name=data.name,
        path=data.path,
        drive_id=data.drive_id,
        client_spec=data.client_spec,
        options=data.options,
        enabled=data.enabled,
    )
    await ensure_share_path(data.path)
    await set_selinux_context(data.path)

    db.add(share)
    await db.commit()
    await db.refresh(share)
    logger.info("NFS share %s created (id=%s)", share.name, share.id)

    await sync_nfs_shares(db)
    await configure_firewall()
    return share


async def get_nfs_shares(db: AsyncSession) -> list[NfsShare]:
    logger.debug("Fetching all NFS shares")
    result = await db.execute(select(NfsShare).order_by(NfsShare.id))
    shares = list(result.scalars().all())
    logger.debug("Found %d NFS shares", len(shares))
    return shares


async def get_nfs_share(db: AsyncSession, share_id: int) -> Optional[NfsShare]:
    logger.debug("Fetching NFS share id=%s", share_id)
    result = await db.execute(select(NfsShare).where(NfsShare.id == share_id))
    share = result.scalar_one_or_none()
    if share:
        logger.debug("Found NFS share: %s", share.name)
    else:
        logger.debug("NFS share id=%s not found", share_id)
    return share


async def sync_nfs_shares(db: AsyncSession) -> None:
    logger.info("Syncing NFS shares to /etc/exports")
    shares = await get_nfs_shares(db)
    enabled = [s for s in shares if s.enabled]
    logger.info("Found %d total shares, %d enabled", len(shares), len(enabled))
    await write_exports(shares)
    await apply_exports()


async def delete_nfs_share(db: AsyncSession, share: NfsShare) -> None:
    logger.info("Deleting NFS share: %s (id=%s)", share.name, share.id)
    await db.delete(share)
    await db.commit()
    logger.info("NFS share %s deleted", share.name)
    await sync_nfs_shares(db)
