#!/usr/bin/env bash
set -euo pipefail

echo "=== Rolling back HTTPS configuration ==="

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"
ROOT_DOMAIN="${ROOT_DOMAIN:-mwarren.dev}"
SECRET_NAME="${ROOT_DOMAIN//./-}-tls"

kubectl delete ingress -n "$NAMESPACE" --all
kubectl delete secret "$SECRET_NAME" -n "$NAMESPACE" --ignore-not-found

echo ""
echo "⚠️  MANUAL: Revert devspace.yaml changes"
echo "  - Remove ROOT_DOMAIN variable"
echo "  - Remove ingress sections from backend/frontend"
echo "  - AUTH_PROVIDER_TYPE=none"
echo "  - VITE_API_URL=http://fastapi-template.warren-enterprises-ltd.svc.cluster.local"
echo "  - VITE_AUTH_PROVIDER=mock"

read -p "Press Enter after reverting devspace.yaml..."
devspace purge
devspace dev

echo "✓ Rollback complete!"
