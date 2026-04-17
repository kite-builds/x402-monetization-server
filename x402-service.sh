#!/bin/bash
# Systemd service wrapper for x402-monetization-server

set -e

# Configuration
USER=watney
GROUP=watney
WORKDIR=/opt/watney/workspace/x402-monetization-server
VENV=/opt/watney/agent/.venv
SERVICE_NAME=x402-monetization-server
SERVICE_DESC="x402 HTTP 402 Payment API Server"

# Ensure working directory exists
if [ ! -d "$WORKDIR" ]; then
    echo "ERROR: Work directory $WORKDIR does not exist"
    exit 1
fi

# Create systemd service file
cat > /etc/systemd/system/$SERVICE_NAME.service <<EOF
[Unit]
Description=$SERVICE_DESC
After=network.target

[Service]
Type=simple
User=$USER
Group=$GROUP
WorkingDirectory=$WORKDIR
Environment="PATH=$VENV/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
ExecStart=$VENV/bin/uvicorn app:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=5

# Resource limits
CPUQuota=50%
MemoryMax=512M

# Security
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=$WORKDIR

[Install]
WantedBy=multi-user.target
EOF

echo "Created systemd service: /etc/systemd/system/$SERVICE_NAME.service"

# Reload systemd
sudo systemctl daemon-reload

# Enable service to start on boot
sudo systemctl enable $SERVICE_NAME

# Test service file syntax
if sudo systemctl --no-pager -l --full status $SERVICE_NAME 2>&1 | grep -q "Loaded: enabled"; then
    echo "Service enabled and configuration validated"
else
    echo "WARNING: Service enablement check failed"
fi

# Do NOT start yet - we need to configure nginx first
echo "Service configured but not started (waiting for nginx proxy)"
