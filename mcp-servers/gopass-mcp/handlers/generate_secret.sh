#!/usr/bin/env bash
# Handler: generate_secret - Generate and store a new password
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"

ARGS="$1"
path=$(echo "$ARGS" | jq -r '.path // empty')
length=$(echo "$ARGS" | jq -r '.length // 32')
symbols=$(echo "$ARGS" | jq -r '.symbols // true')

# Validation
if [[ -z "$path" ]]; then
    echo "Error: path is required"
    exit 1
fi

# Validate path against allowlist
if ! validate_secret_path "$path"; then
    exit 1
fi

# Validate length
if ! [[ "$length" =~ ^[0-9]+$ ]] || [[ "$length" -lt 8 ]] || [[ "$length" -gt 128 ]]; then
    echo "Error: length must be between 8 and 128"
    exit 1
fi

# Build gopass generate command
cmd="gopass generate --force"
if [[ "$symbols" == "true" ]]; then
    cmd="$cmd --symbols"
fi

# Generate secret
if output=$($cmd "$path" "$length" 2>&1); then
    echo "Generated secret: $path"
    echo "  Length: $length"
    echo "  Symbols: $symbols"
    echo ""
    echo "Use get_secret to retrieve (masked by default)."
    audit_log "generate_secret" "$path" "true"
else
    echo "Error: Failed to generate secret '$path'"
    echo "$output"
    exit 1
fi
