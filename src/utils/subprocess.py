import asyncio
import logging
import shutil

from src.utils.config import settings

logger = logging.getLogger(__name__)

_SUDO_CMD = "sudo"


def _resolve_cmd(cmd: list[str], use_sudo: bool | None) -> list[str]:
    if use_sudo is None:
        use_sudo = settings.sudo_enabled
    if use_sudo and shutil.which(_SUDO_CMD):
        if cmd[0] != _SUDO_CMD:
            return [_SUDO_CMD, *cmd]
    return cmd


async def run_command(
    cmd: list[str],
    check: bool = True,
    timeout: int = 60,
    use_sudo: bool | None = None,
) -> tuple[int | None, str, str]:
    resolved = _resolve_cmd(cmd, use_sudo)
    is_sudo = resolved[0] == _SUDO_CMD
    logger.info("Running command: %s", " ".join(resolved))
    if is_sudo:
        logger.debug("Command wrapped with sudo")
    proc = await asyncio.create_subprocess_exec(
        *resolved,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        logger.error("Command timed out after %ds: %s", timeout, " ".join(resolved))
        proc.kill()
        raise RuntimeError(f"Command timed out after {timeout}s: {' '.join(resolved)}")

    stdout_str = stdout.decode().strip()
    stderr_str = stderr.decode().strip()

    if proc.returncode != 0:
        logger.debug(
            "Command stderr: %s",
            stderr_str if stderr_str else "(none)",
        )
        if check:
            logger.error(
                "Command failed (code %s): %s\n%s",
                proc.returncode,
                " ".join(resolved),
                stderr_str,
            )
            raise RuntimeError(
                f"Command failed (code {proc.returncode}): {' '.join(resolved)}\n{stderr_str}"
            )
        else:
            logger.warning(
                "Command returned non-zero (code %s, check=False): %s\n%s",
                proc.returncode,
                " ".join(resolved),
                stderr_str,
            )

    logger.debug(
        "Command completed (code %s, stdout=%d chars)", proc.returncode, len(stdout_str)
    )
    return proc.returncode, stdout_str, stderr_str


async def write_file(
    path: str, content: str, use_sudo: bool | None = None, append: bool = False
) -> None:
    if use_sudo is None:
        use_sudo = settings.sudo_enabled
    mode_label = "append" if append else "write"
    logger.info("Writing file (%s mode): %s (%d chars)", mode_label, path, len(content))
    tee_args = ["tee"]
    if append:
        tee_args.append("-a")
    tee_args.append(path)
    if use_sudo and shutil.which(_SUDO_CMD):
        logger.debug("Writing %s via sudo tee", path)
        proc = await asyncio.create_subprocess_exec(
            _SUDO_CMD,
            *tee_args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await proc.communicate(input=content.encode())
        if proc.returncode != 0:
            logger.error("Failed to write %s: %s", path, stderr.decode().strip())
            raise RuntimeError(f"Failed to write {path}: {stderr.decode().strip()}")
        logger.debug("Successfully wrote %s via sudo tee", path)
    else:
        mode = "a" if append else "w"
        with open(path, mode) as f:
            f.write(content)
        logger.debug("Successfully wrote %s directly", path)
