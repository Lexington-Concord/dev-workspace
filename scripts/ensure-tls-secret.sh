#!/usr/bin/env bash
set -euo pipefail

# Idempotent TLS secret generator
# Creates TLS secret from mkcert certificates if it doesn't exist

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"
ROOT_DOMAIN="${ROOT_DOMAIN:-mwarren.dev}"
SECRET_NAME="${ROOT_DOMAIN}-tls"

# Derive CERT_DIR relative to script location (allows impl copies to work)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CERT_DIR="${CERT_DIR:-$(cd "$SCRIPT_DIR/.." && pwd)/certs}"

# Check if secret already exists
if kubectl get secret "$SECRET_NAME" -n "$NAMESPACE" &>/dev/null; then
  echo "Secret $SECRET_NAME already exists in $NAMESPACE"
  exit 0
fi

# Check if certificates exist
if ! [ -f "$CERT_DIR/${ROOT_DOMAIN}+1.pem" ]; then
  echo "ERROR: Certificate not found at $CERT_DIR/${ROOT_DOMAIN}+1.pem"
  echo "Run: cd $CERT_DIR && mkcert '${ROOT_DOMAIN}' '*.${ROOT_DOMAIN}'"
  exit 1
fi

# Create secret
kubectl create secret tls "$SECRET_NAME" \
  --namespace="$NAMESPACE" \
  --cert="$CERT_DIR/${ROOT_DOMAIN}+1.pem" \
  --key="$CERT_DIR/${ROOT_DOMAIN}+1-key.pem"

echo "Created TLS secret $SECRET_NAME in namespace $NAMESPACE"
