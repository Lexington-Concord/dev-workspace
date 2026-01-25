#!/usr/bin/env bash
# Handler: memory_summary - Get memory statistics and health status
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/sqlite.sh"
source "$SCRIPT_DIR/lib/sync.sh"

MEMORY_DIR="${MEMORY_DIR:-.claude/domain}"

echo "=== Memory Summary ==="
echo ""

# Check if database exists
if ! db_exists; then
    echo "Status: Not initialized"
    echo ""
    echo "Run 'recall' or 'remember' to initialize the database."
    echo "The database will be populated from markdown files in: $MEMORY_DIR"
    exit 0
fi

# Get stats by category
echo "Categories:"
stats=$(db_stats)
if [[ -n "$stats" ]]; then
    while IFS=$'\t' read -r category count; do
        printf "  %-15s: %d entries\n" "$category" "$count"
    done <<< "$stats"
else
    echo "  (no entries)"
fi

echo ""

# Total count
total=$(db_total_count)
echo "Total: $total entries"
echo ""

# Sync status
echo "Sync Status:"
sync_info=$(db_sync_status)
if [[ -n "$sync_info" ]]; then
    IFS=$'\t' read -r last_sync files_synced <<< "$sync_info"
    if [[ -n "$last_sync" ]] && [[ "$last_sync" != "null" ]]; then
        echo "  Last sync: $last_sync"
        echo "  Files synced: $files_synced"
    else
        echo "  Never synced"
    fi
else
    echo "  Never synced"
fi

# Count markdown files
md_count=0
if [[ -d "$MEMORY_DIR" ]]; then
    md_count=$(find "$MEMORY_DIR" -name "*.md" -type f 2>/dev/null | wc -l)
fi
echo "  Markdown files: $md_count"
echo ""

# Database location
echo "Database: $DB_PATH"
if [[ -f "$DB_PATH" ]]; then
    db_size=$(du -h "$DB_PATH" | cut -f1)
    echo "Size: $db_size"
fi
echo ""

# Federation status (placeholder)
echo "Federation:"
echo "  Enabled: false"
echo "  Peers: 0 configured"
