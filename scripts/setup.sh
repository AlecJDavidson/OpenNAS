#!/usr/bin/env bash
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
    echo "This script must be run as root (sudo ./scripts/setup.sh)"
    exit 1
fi

SERVICE_USER="${SUDO_USER:-root}"
SERVICE_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "=== open_nas Setup ==="
echo "Service user: $SERVICE_USER"
echo "Service directory: $SERVICE_DIR"
echo ""

# --------------------------------------------------
# 1. Install system dependencies
# --------------------------------------------------
echo "[1/5] Installing system dependencies..."

dnf install -y \
    nfs-utils \
    samba \
    samba-client \
    policycoreutils-python-utils \
    firewalld \
    python3 \
    python3-pip \
    nodejs \
    2>&1 | tail -1

# --------------------------------------------------
# 2. Create required directories
# --------------------------------------------------
echo "[2/5] Creating directories..."

mkdir -p /mnt/open_nas

# --------------------------------------------------
# 3. Enable and start services
# --------------------------------------------------
echo "[3/5] Enabling system services..."

for svc in firewalld nfs-server rpcbind; do
    systemctl enable --now "$svc" 2>/dev/null || true
done

# --------------------------------------------------
# 4. Configure passwordless sudo for the service user
# --------------------------------------------------
echo "[4/5] Configuring sudoers for $SERVICE_USER..."

SUDOERS_FILE="/etc/sudoers.d/open_nas"

cat > "$SUDOERS_FILE" <<SUDOERS_EOF
# open_nas - Passwordless sudo for NAS management commands
# This file is managed by open_nas. Do not edit manually.

$SERVICE_USER ALL=(root) NOPASSWD: \\
    /usr/bin/mount, \\
    /usr/bin/umount, \\
    /usr/sbin/exportfs, \\
    /usr/bin/firewall-cmd, \\
    /usr/sbin/semanage, \\
    /usr/sbin/restorecon, \\
    /usr/bin/systemctl, \\
    /usr/sbin/smbpasswd, \\
    /usr/sbin/useradd, \\
    /usr/sbin/userdel

Defaults:$SERVICE_USER !requiretty
SUDOERS_EOF

chmod 440 "$SUDOERS_FILE"
visudo -c -f "$SUDOERS_FILE"
echo "  sudoers: OK"

# --------------------------------------------------
# 5. Python virtual environment + dependencies
# --------------------------------------------------
echo "[5/5] Setting up Python virtual environment..."

if [[ ! -d "$SERVICE_DIR/venv" ]]; then
    python3 -m venv "$SERVICE_DIR/venv"
fi

"$SERVICE_DIR/venv/bin/pip" install -r "$SERVICE_DIR/requirements.txt" --quiet
echo "  Python deps: OK"

# --------------------------------------------------
echo ""
echo "=== Setup complete ==="
echo ""
echo "To start the service (as $SERVICE_USER):"
echo "  cd $SERVICE_DIR && source venv/bin/activate && python src/main.py"
echo ""
echo "Or run as a systemd service:"
echo "  cp scripts/open_nas.service /etc/systemd/system/"
echo "  systemctl daemon-reload && systemctl enable --now open_nas"
