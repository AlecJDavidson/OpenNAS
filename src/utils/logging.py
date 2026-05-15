import logging
import logging.handlers
import os
import sys
from pathlib import Path

LOG_FORMAT = "%(asctime)s [%(levelname)-7s] %(name)s:%(lineno)d - %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
LOG_DIR = "/var/log/open_nas"
LOG_FILE = "open_nas.log"
LOG_MAX_BYTES = 10 * 1024 * 1024
LOG_BACKUP_COUNT = 5


def setup_logging(
    level: int = logging.INFO,
    log_to_file: bool = False,
    log_dir: str = LOG_DIR,
    log_file: str = LOG_FILE,
) -> None:
    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)

    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    root_logger.addHandler(console)

    if log_to_file:
        try:
            Path(log_dir).mkdir(parents=True, exist_ok=True)
            file_path = os.path.join(log_dir, log_file)
            file_handler = logging.handlers.RotatingFileHandler(
                file_path,
                maxBytes=LOG_MAX_BYTES,
                backupCount=LOG_BACKUP_COUNT,
            )
            file_handler.setFormatter(formatter)
            root_logger.addHandler(file_handler)
        except OSError as e:
            root_logger.warning("Could not set up file logging to %s: %s", log_dir, e)

    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)


def log_exception(
    logger: logging.Logger,
    message: str,
    *args,
    exc_info: bool = True,
    level: int = logging.ERROR,
) -> None:
    logger.log(level, message, *args, exc_info=exc_info)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
