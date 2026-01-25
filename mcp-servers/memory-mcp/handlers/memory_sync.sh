#!/usr/bin/env bash
# Handler: memory_sync - Sync markdown files to SQLite
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/sqlite.sh"
source "$SCRIPT_DIR/lib/sync.sh"

MEMORY_DIR="${MEMORY_DIR:-.claude/domain}"

# Parse arguments
ARGS="$1"
file=$(echo "$ARGS" | jq -r '.file // empty')

echo "=== Memory Sync ==="
echo ""

# Initialize database if needed
if ! db_exists; then
    echo "Initializing database..."
    init_db
fi

if [[ -n "$file" ]]; then
    # Sync specific file
    echo "Syncing file: $file"
    sync_file "$file"
else
    # Sync all files
    echo "Syncing all files from: $MEMORY_DIR"
    sync_all "$MEMORY_DIR"
fi

echo ""
echo "Sync complete."
