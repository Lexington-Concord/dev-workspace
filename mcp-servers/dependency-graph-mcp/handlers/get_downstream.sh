#!/usr/bin/env bash
# Handler: get_downstream - Get services that depend on this service
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"
source "$SCRIPT_DIR/lib/graph-builder.sh"

ARGS="$1"

# Parse arguments
service=$(echo "$ARGS" | jq -r '.service')
json_output=$(echo "$ARGS" | jq -r '.json_output // false')

# Validate service
if ! validate_service "$service"; then
    exit 1
fi

echo "=== Downstream Dependencies for $service ==="
echo ""
echo "Services that depend on $service:"
echo ""

# Get downstream dependencies
result=$(get_downstream "$service")

if [[ "$json_output" == "true" ]]; then
    echo "$result" | jq .
else
    # Human-readable output
    downstream=$(echo "$result" | jq -c '.downstream[]?')

    if [[ -z "$downstream" ]]; then
        echo "  (none detected)"
    else
        while IFS= read -r dep; do
            dep_source=$(echo "$dep" | jq -r '.source')
            dep_type=$(echo "$dep" | jq -r '.type')
            file=$(echo "$dep" | jq -r '.evidence.file // "unknown"')
            echo "  ← $dep_source ($dep_type)"
            echo "    Evidence: $file"
        done <<< "$downstream"
    fi
fi

exit 0
