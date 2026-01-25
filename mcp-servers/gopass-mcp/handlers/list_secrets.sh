#!/usr/bin/env bash
# Handler: list_secrets - List available secrets from gopass
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"

ARGS="$1"
prefix=$(echo "$ARGS" | jq -r '.prefix // empty')

echo "=== Available Secrets ==="
echo ""

# Get list from gopass
if output=$(gopass list --flat 2>&1); then
    # Filter by prefix if provided
    if [[ -n "$prefix" ]]; then
        filtered=$(echo "$output" | grep "^$prefix" || true)
        if [[ -z "$filtered" ]]; then
            echo "No secrets found with prefix: $prefix"
        else
            echo "$filtered"
            echo ""
            echo "Found: $(echo "$filtered" | wc -l) secrets with prefix '$prefix'"
        fi
    else
        echo "$output"
        echo ""
        echo "Total: $(echo "$output" | wc -l) secrets"
    fi
else
    echo "Error: Failed to list secrets"
    echo "$output"
    exit 1
fi
