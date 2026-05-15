import io
import json
import logging
import os
import shutil
import tarfile
import tempfile

import aiosqlite

from src.utils.logging import log_exception

logger = logging.getLogger(__name__)

BACKUP_PREFIX = "open_nas_backup"
CONFIG_FILE = "config.json"
DB_FILE = "open_nas.db"


def _project_root() -> str:
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _db_path() -> str:
    return os.path.join(_project_root(), DB_FILE)


def _config_path() -> str:
    return os.path.join(_project_root(), "config", CONFIG_FILE)


async def create_backup() -> bytes:
    logger.info("Creating configuration backup")
    buf = io.BytesIO()

    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        db_path = _db_path()
        if os.path.isfile(db_path):
            logger.debug("Adding database to backup: %s", db_path)
            tar.add(db_path, arcname=DB_FILE)
        else:
            logger.warning("Database file not found at %s, skipping", db_path)

        cfg_path = _config_path()
        if os.path.isfile(cfg_path):
            logger.debug("Adding config to backup: %s", cfg_path)
            tar.add(cfg_path, arcname=CONFIG_FILE)
        else:
            logger.warning("Config file not found at %s, skipping", cfg_path)

    data = buf.getvalue()
    logger.info("Backup created: %d bytes", len(data))
    return data


async def restore_backup(upload_data: bytes) -> dict:
    logger.info(
        "Starting configuration restore from uploaded backup (%d bytes)",
        len(upload_data),
    )

    tmp_dir = tempfile.mkdtemp(prefix=f"{BACKUP_PREFIX}_")
    try:
        buf = io.BytesIO(upload_data)
        with tarfile.open(fileobj=buf, mode="r:gz") as tar:
            tar.extractall(path=tmp_dir)

        extracted_files = set(os.listdir(tmp_dir))
        logger.debug("Extracted files: %s", extracted_files)

        has_db = DB_FILE in extracted_files
        has_cfg = CONFIG_FILE in extracted_files

        if not has_db and not has_cfg:
            raise RuntimeError(
                f"Invalid backup: neither {DB_FILE} nor {CONFIG_FILE} found in archive"
            )

        if has_db:
            tmp_db = os.path.join(tmp_dir, DB_FILE)
            try:
                conn = await aiosqlite.connect(tmp_db)
                await conn.execute("SELECT COUNT(*) FROM drives")
                await conn.close()
            except Exception as e:
                raise RuntimeError(f"Invalid SQLite database in backup: {e}")

            db_path = _db_path()
            backup_db = db_path + ".bak"
            if os.path.isfile(db_path):
                logger.info("Backing up current database to %s", backup_db)
                shutil.copy2(db_path, backup_db)
            logger.info("Restoring database: %s -> %s", tmp_db, db_path)
            shutil.copy2(tmp_db, db_path)

        if has_cfg:
            cfg_path = _config_path()
            tmp_cfg = os.path.join(tmp_dir, CONFIG_FILE)
            try:
                with open(tmp_cfg) as f:
                    json.load(f)
            except json.JSONDecodeError as e:
                raise RuntimeError(f"Invalid config.json in backup: {e}")

            backup_cfg = cfg_path + ".bak"
            if os.path.isfile(cfg_path):
                logger.info("Backing up current config to %s", backup_cfg)
                shutil.copy2(cfg_path, backup_cfg)
            logger.info("Restoring config: %s -> %s", tmp_cfg, cfg_path)
            shutil.copy2(tmp_cfg, cfg_path)

        logger.info("Restore complete")

        return {
            "restored_db": has_db,
            "restored_config": has_cfg,
            "message": (
                "Configuration restored. Restart the service for changes to take effect."
            ),
        }

    except RuntimeError:
        raise
    except Exception as e:
        log_exception(logger, "Unexpected error during restore")
        raise RuntimeError(f"Restore failed: {e}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
