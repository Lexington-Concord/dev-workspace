#!/usr/bin/env bash
# Handler: alembic_current - Show current migration revision
set -euo pipefail

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"

echo "=== Current Migration Revision ==="
echo ""

# Change to workspace directory
cd /home/matthew/workspace/meta-work

# Execute alembic current in the backend container
devspace enter \
    --container api \
    --namespace "$NAMESPACE" \
    --label-selector "app.kubernetes.io/name=devspace-app" \
    -- sh -lc "export DATABASE_URL=\"postgresql+asyncpg://\$POSTGRES_USER:\$POSTGRES_PASSWORD@postgres.warren-enterprises-ltd.svc.cluster.local:5432/\$POSTGRES_DB\" && uv run alembic current" 2>&1
