#!/usr/bin/env bash
set -euo pipefail

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"
SECRET_NAME="kratos-secret"

if kubectl get secret "$SECRET_NAME" -n "$NAMESPACE" &>/dev/null; then
  echo "Secret $SECRET_NAME already exists"
  exit 0
fi

# Verify postgres-secret exists before attempting to read it
if ! kubectl get secret postgres-secret -n "$NAMESPACE" &>/dev/null; then
  echo "Error: postgres-secret not found in namespace $NAMESPACE"
  echo "Run scripts/ensure-db-secret.sh first"
  exit 1
fi

POSTGRES_USER=$(kubectl get secret postgres-secret -n "$NAMESPACE" -o jsonpath='{.data.POSTGRES_USER}' | base64 -d)
POSTGRES_PASSWORD=$(kubectl get secret postgres-secret -n "$NAMESPACE" -o jsonpath='{.data.POSTGRES_PASSWORD}' | base64 -d)

DSN="postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres.${NAMESPACE}.svc.cluster.local:5432/kratos"

SECRETS_COOKIE=$(openssl rand -base64 32)
SECRETS_CIPHER=$(openssl rand -hex 16)  # 16 bytes → 32 hex characters (max 32 chars)

kubectl create secret generic "$SECRET_NAME" \
  --namespace="$NAMESPACE" \
  --from-literal=DSN="$DSN" \
  --from-literal=SECRETS_COOKIE="$SECRETS_COOKIE" \
  --from-literal=SECRETS_CIPHER="$SECRETS_CIPHER"

echo "✓ Created secret $SECRET_NAME"
