#!/usr/bin/env bash
set -euo pipefail

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"
SECRET_NAME="ory-credentials"

ORY_CLIENT_ID="${ORY_CLIENT_ID:-}"
ORY_CLIENT_SECRET="${ORY_CLIENT_SECRET:-}"

if [ -z "$ORY_CLIENT_ID" ] || [ -z "$ORY_CLIENT_SECRET" ]; then
  echo "ERROR: Set ORY_CLIENT_ID and ORY_CLIENT_SECRET environment variables"
  echo "Example:"
  echo "  export ORY_CLIENT_ID='your-client-id'"
  echo "  export ORY_CLIENT_SECRET='your-client-secret'"
  exit 1
fi

kubectl create secret generic "$SECRET_NAME" \
  --namespace="$NAMESPACE" \
  --from-literal=CLIENT_ID="$ORY_CLIENT_ID" \
  --from-literal=CLIENT_SECRET="$ORY_CLIENT_SECRET" \
  --dry-run=client -o yaml | kubectl apply -f -

echo "✓ Created/updated secret $SECRET_NAME in namespace $NAMESPACE"
