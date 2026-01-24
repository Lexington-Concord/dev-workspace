#!/usr/bin/env bash
# Handler: devspace_logs - Get service logs
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"
ARGS="$1"

service=$(echo "$ARGS" | jq -r '.service // empty')
lines=$(echo "$ARGS" | jq -r '.lines // 100')

if [[ -z "$service" ]]; then
    echo "Error: service is required"
    exit 1
fi

if ! validate_service "$service"; then
    echo "Error: Invalid service '$service'. Allowed: backend, frontend, postgres, postgres-mcp"
    exit 1
fi

# Cap lines at 500
if [[ "$lines" -gt 500 ]]; then
    lines=500
fi

selector=$(get_service_selector "$service")
container=$(get_container_name "$service")

echo "=== Logs for $service (last $lines lines) ==="
echo ""

if [[ "$service" == "postgres" ]]; then
    # Postgres uses StatefulSet, different selector
    kubectl logs -n "$NAMESPACE" -l "app=postgres" --tail="$lines" 2>&1
else
    devspace logs -n "$NAMESPACE" -l "$selector" --container "$container" --tail "$lines" 2>&1 || \
        kubectl logs -n "$NAMESPACE" -l "$selector" -c "$container" --tail="$lines" 2>&1
fi
