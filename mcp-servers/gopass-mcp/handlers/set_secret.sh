#!/usr/bin/env bash
# Handler: set_secret - Create or update a secret
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"

ARGS="$1"
path=$(echo "$ARGS" | jq -r '.path // empty')
value=$(echo "$ARGS" | jq -r '.value // empty')
force=$(echo "$ARGS" | jq -r '.force // false')

# Validation
if [[ -z "$path" ]]; then
    echo "Error: path is required"
    exit 1
fi

if [[ -z "$value" ]]; then
    echo "Error: value is required"
    exit 1
fi

# Validate path against allowlist
if ! validate_secret_path "$path"; then
    exit 1
fi

# Check value for dangerous patterns
if ! check_dangerous_value "$value"; then
    exit 1
fi

# Check if secret exists
exists=false
if gopass show "$path" >/dev/null 2>&1; then
    exists=true
fi

# Build gopass command
cmd="gopass insert"
if [[ "$force" == "true" ]] || [[ "$exists" == "false" ]]; then
    cmd="$cmd --force"
fi

# Insert secret
if echo "$value" | $cmd "$path" 2>&1; then
    if [[ "$exists" == "true" ]]; then
        echo "Updated secret: $path"
    else
        echo "Created secret: $path"
    fi
    audit_log "set_secret" "$path" "true"
else
    echo "Error: Failed to store secret '$path'"
    exit 1
fi
