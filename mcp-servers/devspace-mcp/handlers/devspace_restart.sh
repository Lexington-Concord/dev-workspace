#!/usr/bin/env bash
# Handler: devspace_restart - Restart a service pod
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
    echo "Error: Invalid service '$service'. Allowed: backend, frontend, postgres, postgres-mcp"
    exit 1
fi

echo "=== Restarting $service ==="
echo ""

case "$service" in
    backend)
        kubectl rollout restart deployment/devspace-app-backend -n "$NAMESPACE" 2>&1
        echo "Backend deployment restart initiated"
        ;;
    frontend)
        kubectl rollout restart deployment/devspace-app-frontend -n "$NAMESPACE" 2>&1
        echo "Frontend deployment restart initiated"
        ;;
    postgres)
        # StatefulSet restart
        kubectl rollout restart statefulset/postgres -n "$NAMESPACE" 2>&1
        echo "Postgres statefulset restart initiated"
        ;;
    postgres-mcp)
        kubectl rollout restart deployment/devspace-app-postgres-mcp -n "$NAMESPACE" 2>&1
        echo "Postgres-mcp deployment restart initiated"
        ;;
    all)
        echo "Restarting all services..."
        kubectl rollout restart deployment -n "$NAMESPACE" 2>&1 || true
        kubectl rollout restart statefulset -n "$NAMESPACE" 2>&1 || true
        echo "All deployments and statefulsets restart initiated"
        ;;
esac

echo ""
echo "Use 'devspace_status' to check restart progress"
