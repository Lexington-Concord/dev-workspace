#!/usr/bin/env bash
# Handler: alembic_upgrade - Run pending database migrations
set -euo pipefail

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"

echo "=== Running Alembic Migrations ==="
echo ""

# Change to workspace directory for devspace commands
cd /home/matthew/workspace/meta-work

# Use the existing devspace command
devspace run alembic-upgrade 2>&1

echo ""
echo "Migration complete. Use 'alembic_current' to verify."
