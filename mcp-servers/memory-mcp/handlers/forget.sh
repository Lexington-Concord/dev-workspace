#!/usr/bin/env bash
# Handler: forget - Remove a memory entry from index
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"
source "$SCRIPT_DIR/lib/sqlite.sh"

# Parse arguments
ARGS="$1"
category=$(echo "$ARGS" | jq -r '.category // empty')
key=$(echo "$ARGS" | jq -r '.key // empty')
delete_from_markdown=$(echo "$ARGS" | jq -r '.delete_from_markdown // false')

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

# Check if database exists
if ! db_exists; then
    echo "Error: Memory database not initialized"
    exit 1
fi

# Check if entry exists
existing=$(db_query "SELECT key FROM memories WHERE category = '$category' AND key = '${key//\'/\'\'}' LIMIT 1;")
if [[ -z "$existing" ]]; then
    echo "Error: Memory entry not found: [$category] $key"
    exit 1
fi

# Delete from SQLite
db_delete_memory "$category" "$key"

echo "=== Memory Forgotten ==="
echo ""
echo "Category: $category"
echo "Key: $key"
echo ""
echo "Removed from SQLite index."

# Note about markdown
if [[ "$delete_from_markdown" == "true" ]]; then
    echo ""
    echo "Warning: Markdown file editing not implemented."
    echo "The entry remains in the source markdown file."
    echo "Please manually remove it if needed."
else
    echo ""
    echo "Note: Entry remains in source markdown file."
    echo "Use delete_from_markdown=true to attempt removal (not yet implemented)."
fi
