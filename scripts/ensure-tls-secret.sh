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

# Generate certificates if they don't exist
if ! [ -f "$CERT_DIR/${ROOT_DOMAIN}+1.pem" ]; then
  echo "Generating TLS certificates for ${ROOT_DOMAIN}..."

  # Check if mkcert is installed
  if ! command -v mkcert &>/dev/null; then
    echo "ERROR: mkcert is not installed"
    echo "Install it: https://github.com/FiloSottile/mkcert#installation"
    exit 1
  fi

  # Create certs directory if needed
  mkdir -p "$CERT_DIR"

  # Generate certs
  (cd "$CERT_DIR" && mkcert "${ROOT_DOMAIN}" "*.${ROOT_DOMAIN}")

  echo "✓ Generated TLS certificates"
fi

# Create secret
kubectl create secret tls "$SECRET_NAME" \
  --namespace="$NAMESPACE" \
  --cert="$CERT_DIR/${ROOT_DOMAIN}+1.pem" \
  --key="$CERT_DIR/${ROOT_DOMAIN}+1-key.pem"

echo "Created TLS secret $SECRET_NAME in namespace $NAMESPACE"
