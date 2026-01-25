#!/usr/bin/env bash
# Handler: get_secret - Retrieve secret value with masking
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"
source "$SCRIPT_DIR/lib/masking.sh"

ARGS="$1"
path=$(echo "$ARGS" | jq -r '.path // empty')
unsafe=$(echo "$ARGS" | jq -r '.unsafe // false')

# Validation
if [[ -z "$path" ]]; then
    echo "Error: path is required"
    exit 1
fi

# Validate path against allowlist
if ! validate_secret_path "$path"; then
    exit 1
fi

# Retrieve secret from gopass
if output=$(gopass show --noparsing "$path" 2>&1); then
    # Get first line (password) for masking
    password=$(echo "$output" | head -1)

    if [[ "$unsafe" == "true" ]]; then
        echo "=== Secret: $path ==="
        echo ""
        echo "$output"
        echo ""
        audit_log "get_secret" "$path" "false"
    else
        masked=$(apply_masking "$password" "$path" "false")
        echo "=== Secret: $path ==="
        echo ""
        echo "Value: $masked"
        echo ""
        echo "Use unsafe=true to reveal full secret."
        audit_log "get_secret" "$path" "true"
    fi
else
    echo "Error: Failed to retrieve secret '$path'"
    echo "$output"
    exit 1
fi
