# OpenNAS

A self-hosted NAS management service for RHEL based distro's. Provides a web UI to manage drives, create NFS file shares, and share drive contents with clients on the local network. Runs as a system service with a Python / FastAPI REST backend and a React frontend.

## Features

- **Drive Management** — Discover, mount, unmount, and manage block devices with fstab persistence
- **NFS Shares** — Create and manage NFS exports with SELinux and firewalld integration
- **SMART Monitoring** — View drive health metrics and temperature data
- **User Management** — Role-based access control (admin/read-only) with JWT authentication
- **System Dashboard** — Real-time system status, disk usage, service health
- **Backup & Restore** — One-click export/import of all configuration and database
- **Web UI** — Responsive React frontend (Vite + TypeScript + Tailwind CSS)

## Architecture

| Layer | Technology |
|---|---|
| Backend | Python / FastAPI (async) |
| Frontend | React + TypeScript + Vite + Tailwind CSS |
| Database | SQLite via SQLAlchemy (async) |
| Auth | JWT (python-jose) + bcrypt password hashing |

```
open_nas/
├── src/
│   ├── api/        # REST endpoints (drives, nfs, users, auth, system, smart, backup)
│   ├── services/   # Business logic (mounting, exports, SELinux, firewall)
│   ├── models/     # Pydantic + SQLAlchemy models
│   └── utils/      # Subprocess wrappers, config, logging
├── frontend/       # React SPA
├── config/         # Application configuration
└── scripts/        # Setup script + systemd unit
```

## Requirements

- Rocky Linux 9+ (or RHEL 9-compatible) with SELinux enabled
- Python 3.10+
- Node.js 18+ (for frontend builds)
- System packages: `nfs-utils`, `samba`, `samba-client`, `policycoreutils-python-utils`, `firewalld`

## Quick Start

### Automated Setup

```bash
sudo ./scripts/setup.sh
```

This installs dependencies, creates the mount directory, enables system services, configures passwordless sudo for the required commands, and sets up the Python virtual environment.

### Manual Setup

```bash
# Backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Frontend
cd frontend && npm install && npm run build && cd ..

# Configuration
cp config/config.json /opt/open_nas/config/

# Start
python3 src/main.py
```

### Systemd Service

```bash
cp scripts/open_nas.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now open_nas
```

## Configuration

Edit `config/config.json`:

```json
{
  "database_url": "sqlite+aiosqlite:///./open_nas.db",
  "mount_base_dir": "/mnt/open_nas",
  "nfs_exports_path": "/etc/exports",
  "firewall_zone": "public"
}
```

## Usage

### Initial Setup

On first startup, a default admin user is created automatically:
- **Username:** `admin`
- **Password:** `admin`

**Change the password immediately** via the web UI or API.

### Web UI

Navigate to `http://<nas-server-ip>:8000` after starting the service.

### API Endpoints

| Method | Path | Description |
|---|---|---|
| **Auth** | | |
| POST | `/api/auth/login` | Authenticate and receive JWT |
| POST | `/api/auth/change-password` | Change current user's password |
| **Users** (admin only) | | |
| GET | `/api/users/` | List all users |
| POST | `/api/users/` | Create a user |
| PATCH | `/api/users/{id}` | Update user password/role |
| DELETE | `/api/users/{id}` | Delete a user |
| **Drives** | | |
| GET | `/api/drives/` | List configured drives |
| GET | `/api/drives/available` | Scan for available block devices |
| POST | `/api/drives/` | Register a new drive |
| POST | `/api/drives/{id}/mount` | Mount a drive |
| POST | `/api/drives/{id}/unmount` | Unmount a drive |
| PATCH | `/api/drives/{id}` | Update drive name/options |
| DELETE | `/api/drives/{id}` | Remove a drive |
| **NFS Shares** | | |
| GET | `/api/shares/nfs/` | List NFS shares |
| POST | `/api/shares/nfs/` | Create an NFS share |
| PATCH | `/api/shares/nfs/{id}` | Update share config |
| DELETE | `/api/shares/nfs/{id}` | Delete an NFS share |
| POST | `/api/shares/nfs/refresh` | Re-apply all NFS exports |
| **System** | | |
| GET | `/api/system/status` | System health, disk usage, services |
| **SMART** | | |
| GET | `/api/smart/` | Drive SMART health data |
| **Backup** (admin only) | | |
| GET | `/api/backup/export` | Download configuration backup (.tar.gz) |
| POST | `/api/backup/restore` | Upload and restore a backup |

### NFS Share Creation

When creating an NFS share, the service:
1. Sets the SELinux file context (`nfs_t`) on the export directory
2. Opens firewalld for NFS services (`nfs3`, `nfs4`, `mountd`, `rpc-bind`)
3. Writes the export entry to `/etc/exports`
4. Runs `exportfs -r` to apply changes

### Backup & Restore

The backup endpoint exports the SQLite database and configuration as a gzipped tarball. Restoring uploads this file and replays the config.

## Development

```bash
# Backend (with hot reload)
uvicorn src.main:app --reload

# Frontend dev server
cd frontend && npm run dev

# Lint & format
ruff check .
black .

# Type check
pyright
```

The development frontend runs on port 5173 and proxies API requests to the backend on port 8000.

## Disclaimer

This software is provided "as is", without warranty of any kind, express or implied, including but not limited to the warranties of merchantability, fitness for a particular purpose, and noninfringement. In no event shall the authors or copyright holders be liable for any claim, damages, or other liability, whether in an action of contract, tort, or otherwise, arising from, out of, or in connection with the software or the use or other dealings in the software.

You are using this free software at your own risk. The authors assume no liability for data loss, system damage, or any other damages resulting from its use.

## License

AGPL-3.0-only
