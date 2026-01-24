#!/usr/bin/env bash
# Handler: alembic_history - Show migration history
set -euo pipefail

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"

echo "=== Alembic Migration History ==="
echo ""

# Change to workspace directory
cd /home/matthew/workspace/meta-work

# Execute alembic history in the backend container
devspace enter \
    --container api \
    --namespace "$NAMESPACE" \
    --label-selector "app.kubernetes.io/name=devspace-app" \
    -- sh -lc "export DATABASE_URL=\"postgresql+asyncpg://\$POSTGRES_USER:\$POSTGRES_PASSWORD@postgres.warren-enterprises-ltd.svc.cluster.local:5432/\$POSTGRES_DB\" && uv run alembic history --verbose" 2>&1
