#!/usr/bin/env bash
# Handler: get_upstream - Get services that a service depends on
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

echo "=== Upstream Dependencies for $service ==="
echo ""
echo "Services that $service depends on:"
echo ""

# Get upstream dependencies
result=$(get_upstream "$service")

if [[ "$json_output" == "true" ]]; then
    echo "$result" | jq .
else
    # Human-readable output
    upstream=$(echo "$result" | jq -c '.upstream[]?')

    if [[ -z "$upstream" ]]; then
        echo "  (none detected)"
    else
        while IFS= read -r dep; do
            target=$(echo "$dep" | jq -r '.target')
            dep_type=$(echo "$dep" | jq -r '.type')
            file=$(echo "$dep" | jq -r '.evidence.file // "unknown"')
            echo "  → $target ($dep_type)"
            echo "    Evidence: $file"
        done <<< "$upstream"
    fi
fi

exit 0
