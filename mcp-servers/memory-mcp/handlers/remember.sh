#!/usr/bin/env bash
# Handler: remember - Store a memory entry
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"
source "$SCRIPT_DIR/lib/sqlite.sh"
source "$SCRIPT_DIR/lib/sync.sh"

# Parse arguments
ARGS="$1"
category=$(echo "$ARGS" | jq -r '.category // empty')
key=$(echo "$ARGS" | jq -r '.key // empty')
value=$(echo "$ARGS" | jq -r '.value // empty')
update_markdown=$(echo "$ARGS" | jq -r '.update_markdown // true')

# Validate inputs
if [[ -z "$category" ]]; then
    echo "Error: category is required"
    exit 1
fi

if ! validate_category "$category"; then
    echo "Error: Invalid category '$category'. Allowed: ${ALLOWED_CATEGORIES[*]}"
    exit 1
fi

if [[ -z "$key" ]]; then
    echo "Error: key is required"
    exit 1
fi

if ! validate_key "$key"; then
    exit 1
fi

if [[ -z "$value" ]]; then
    echo "Error: value is required"
    exit 1
fi

# Initialize database if needed
if ! db_exists; then
    init_db
fi

# Store in SQLite
db_upsert_memory "$category" "$key" "$value" "" ""

echo "=== Memory Stored ==="
echo ""
echo "Category: $category"
echo "Key: $key"
echo "Value: $(echo "$value" | head -c 200)$(if [[ ${#value} -gt 200 ]]; then echo "..."; fi)"
echo ""

# Optionally update markdown file
if [[ "$update_markdown" == "true" ]]; then
    if append_to_markdown "$category" "$key" "$value" 2>/dev/null; then
        echo "Also appended to markdown file"
    else
        echo "Note: Could not append to markdown file (file may not exist)"
    fi
fi

echo ""
echo "Memory stored successfully."
