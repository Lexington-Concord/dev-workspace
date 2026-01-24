#!/usr/bin/env bash
# Handler: devspace_redeploy - Rebuild and redeploy a service
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"
ARGS="$1"

service=$(echo "$ARGS" | jq -r '.service // empty')

if [[ -z "$service" ]]; then
    echo "Error: service is required"
    exit 1
fi

if ! validate_service "$service"; then
    echo "Error: Invalid service '$service'. Allowed: backend, frontend, postgres, postgres-mcp, all"
    exit 1
fi

echo "=== Redeploying $service ==="
echo ""

# Change to workspace directory for devspace commands
cd /home/matthew/workspace/meta-work

case "$service" in
    all)
        echo "Rebuilding and redeploying all services..."
        devspace deploy --force-build 2>&1
        ;;
    backend|frontend)
        echo "Rebuilding and redeploying $service..."
        devspace deploy "$service" --force-build 2>&1
        ;;
    postgres|postgres-mcp)
        echo "Redeploying $service (no build required)..."
        devspace deploy "$service" 2>&1
        ;;
esac

echo ""
echo "Redeploy complete. Use 'devspace_status' to verify."
