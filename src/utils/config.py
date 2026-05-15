import secrets
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./open_nas.db"
    mount_base_dir: str = "/mnt/open_nas"
    nfs_exports_path: str = "/etc/exports"
    firewall_zone: str = "public"
    smb_conf_path: str = "/etc/samba/smb.conf"

    # Sudo
    sudo_enabled: bool = True

    # Auth
    jwt_secret: str = secrets.token_urlsafe(32)
    jwt_algorithm: str = "HS256"
    jwt_expire_hours: int = 24
    admin_username: str = "admin"
    admin_password: str = "admin"


settings = Settings()
