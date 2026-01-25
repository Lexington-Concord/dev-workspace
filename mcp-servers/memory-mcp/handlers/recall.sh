#!/usr/bin/env bash
# Handler: recall - Search memories using FTS5
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"
source "$SCRIPT_DIR/lib/sqlite.sh"
source "$SCRIPT_DIR/lib/sync.sh"

# Parse arguments
ARGS="$1"
query=$(echo "$ARGS" | jq -r '.query // empty')
categories=$(echo "$ARGS" | jq -r '.categories // [] | join(",")')
limit=$(echo "$ARGS" | jq -r '.limit // 10')
include_federated=$(echo "$ARGS" | jq -r '.include_federated // false')

# Validate query
if [[ -z "$query" ]]; then
    echo "Error: query is required"
    exit 1
fi

# Cap limit at 50
if [[ "$limit" -gt 50 ]]; then
    limit=50
fi

# Initialize and sync if database doesn't exist
if ! db_exists; then
    echo "Initializing memory database..."
    init_db
    sync_all "${MEMORY_DIR:-.claude/domain}" >/dev/null
fi

# Run search and format results using Python
export DB_PATH
python3 << PYEOF
import sqlite3
import os
import sys

db_path = os.environ.get('DB_PATH', '$DB_PATH')
query = '''$query'''
categories = [c for c in '''$categories'''.split(',') if c]
limit = int('$limit')
include_federated = '''$include_federated''' == 'true'

print("=== Memory Search Results ===")
print()
print(f"Query: {query}")
if categories:
    print(f"Categories: {', '.join(categories)}")
print()

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

results = []
try:
    # Check if FTS table exists
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='memories_fts'")
    has_fts = cursor.fetchone() is not None

    if has_fts:
        # FTS search
        sql = '''
        SELECT m.category, m.key, m.value, m.source_file, bm25(memories_fts) as rank
        FROM memories_fts f
        JOIN memories m ON f.rowid = m.id
        WHERE memories_fts MATCH ?
        '''
        params = [query]

        if categories:
            placeholders = ','.join('?' * len(categories))
            sql += f' AND m.category IN ({placeholders})'
            params.extend(categories)

        sql += ' ORDER BY rank LIMIT ?'
        params.append(limit)

        cursor.execute(sql, params)
        results = cursor.fetchall()
    else:
        raise sqlite3.OperationalError("No FTS")

except sqlite3.OperationalError:
    # Fallback to LIKE search
    sql = '''
    SELECT category, key, value, source_file, 0 as rank
    FROM memories
    WHERE (key LIKE ? OR value LIKE ?)
    '''
    like_query = f'%{query}%'
    params = [like_query, like_query]

    if categories:
        placeholders = ','.join('?' * len(categories))
        sql += f' AND category IN ({placeholders})'
        params.extend(categories)

    sql += ' ORDER BY updated_at DESC LIMIT ?'
    params.append(limit)

    cursor.execute(sql, params)
    results = cursor.fetchall()

conn.close()

if not results:
    print("No results found.")
    sys.exit(0)

print("--- Results ---")
print()

for i, (cat, key, value, source, rank) in enumerate(results, 1):
    print(f"[{i}] [{cat}] {key}")
    print(f"    Source: {source or '(inline)'}")
    # Show first 300 chars, replace newlines with spaces
    preview = value[:300].replace('\n', ' ').replace('\t', ' ')
    if len(value) > 300:
        preview += "..."
    print(f"    {preview}")
    print()

print("---")
print(f"Found {len(results)} result(s)")

if include_federated:
    print()
    print("Note: Federation not yet implemented")
PYEOF
