#!/usr/bin/env bash
# Handler: container_exec - Execute a safe diagnostic command inside a container
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"
ARGS="$1"

service=$(echo "$ARGS" | jq -r '.service // empty')
command=$(echo "$ARGS" | jq -r '.command // empty')

if [[ -z "$service" ]]; then
    echo "Error: service is required"
    exit 1
fi

if [[ -z "$command" ]]; then
    echo "Error: command is required"
    exit 1
fi

# Only allow backend and frontend for exec
if [[ "$service" != "backend" && "$service" != "frontend" ]]; then
    echo "Error: container_exec only allowed for 'backend' or 'frontend'"
    exit 1
fi

# Validate command is in allowlist
if ! validate_command "$command"; then
    echo "Error: Command not allowed. Allowed commands: ${ALLOWED_COMMANDS[*]}"
    exit 1
fi

# Check for dangerous patterns
if ! check_dangerous_patterns "$command"; then
    echo "Error: Command contains dangerous patterns"
    exit 1
fi

selector=$(get_service_selector "$service")
container=$(get_container_name "$service")

echo "=== Executing in $service container ==="
echo "Command: $command"
echo ""

devspace enter \
    --container "$container" \
    --namespace "$NAMESPACE" \
    --label-selector "$selector" \
    -- sh -c "$command" 2>&1
