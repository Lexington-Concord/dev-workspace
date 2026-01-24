#!/usr/bin/env bash
# Handler: alembic_revision - Generate a new migration file
set -euo pipefail

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"
ARGS="$1"

message=$(echo "$ARGS" | jq -r '.message // empty')

if [[ -z "$message" ]]; then
    echo "Error: message is required for migration"
    exit 1
fi

# Sanitize message - only allow alphanumeric, spaces, underscores, hyphens
if [[ ! "$message" =~ ^[a-zA-Z0-9\ _-]+$ ]]; then
    echo "Error: message can only contain alphanumeric characters, spaces, underscores, and hyphens"
    exit 1
fi

echo "=== Generating New Migration ==="
echo "Message: $message"
echo ""

# Change to workspace directory
cd /home/matthew/workspace/meta-work

# Execute alembic revision in the backend container
devspace enter \
    --container api \
    --namespace "$NAMESPACE" \
    --label-selector "app.kubernetes.io/name=devspace-app" \
    -- sh -lc "export DATABASE_URL=\"postgresql+asyncpg://\$POSTGRES_USER:\$POSTGRES_PASSWORD@postgres.warren-enterprises-ltd.svc.cluster.local:5432/\$POSTGRES_DB\" && uv run alembic revision --autogenerate -m \"$message\"" 2>&1

echo ""
echo "Migration file generated. Check fastapi-template/alembic/versions/ for the new file."
echo "Review and edit the migration before running 'alembic_upgrade'."
