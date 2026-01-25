#!/usr/bin/env bash
set -euo pipefail

HOSTS_FILE="/etc/hosts"
ROOT_DOMAIN="${ROOT_DOMAIN:-mwarren.dev}"
MARKER="# meta-work k3d cluster (${ROOT_DOMAIN})"

if grep -q "$ROOT_DOMAIN" "$HOSTS_FILE"; then
  echo "✓ /etc/hosts already configured for $ROOT_DOMAIN"
  exit 0
fi

echo "Adding $ROOT_DOMAIN domains to /etc/hosts..."
sudo tee -a "$HOSTS_FILE" <<EOF

$MARKER
127.0.0.1  api.${ROOT_DOMAIN}
127.0.0.1  app.${ROOT_DOMAIN}
EOF

echo "✓ /etc/hosts updated for $ROOT_DOMAIN"
