#!/usr/bin/env bash
set -euo pipefail

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"
ROOT_DOMAIN="${ROOT_DOMAIN:-mwarren.dev}"
SECRET_NAME="${ROOT_DOMAIN//./-}-tls"  # mwarren.dev → mwarren-dev-tls
CERT_DIR="/home/matthew/workspace/meta-work/certs"

if ! [ -f "$CERT_DIR/${ROOT_DOMAIN}+1.pem" ]; then
  echo "ERROR: Certificate not found at $CERT_DIR/${ROOT_DOMAIN}+1.pem"
  echo "Run: cd $CERT_DIR && mkcert '${ROOT_DOMAIN}' '*.${ROOT_DOMAIN}'"
  exit 1
fi

kubectl delete secret "$SECRET_NAME" -n "$NAMESPACE" --ignore-not-found

kubectl create secret tls "$SECRET_NAME" \
  --namespace="$NAMESPACE" \
  --cert="$CERT_DIR/${ROOT_DOMAIN}+1.pem" \
  --key="$CERT_DIR/${ROOT_DOMAIN}+1-key.pem"

echo "✓ Created TLS secret $SECRET_NAME in namespace $NAMESPACE"
