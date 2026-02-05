#!/bin/sh
set -e

MANAGEMENT_FILE="/CLIProxyAPI/static/management.html"
DOWNLOAD_URL="https://github.com/router-for-me/Cli-Proxy-API-Management-Center/releases/latest/download/management.html"

if [ ! -f "$MANAGEMENT_FILE" ]; then
    echo "management.html not found in $MANAGEMENT_FILE. Downloading..."
    
    if wget -q -O "$MANAGEMENT_FILE" "$DOWNLOAD_URL"; then
        echo "Download successful."
    else
        echo "Download failed. The service might start without the management UI."
    fi
else
    echo "management.html already exists. Skipping download."
fi

exec "$@"
