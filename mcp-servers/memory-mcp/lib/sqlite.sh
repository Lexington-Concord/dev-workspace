#!/usr/bin/env bash
# SQLite utilities for Memory MCP server
# Uses Python's sqlite3 module for portability

CACHE_DIR="${CACHE_DIR:-$(dirname "${BASH_SOURCE[0]}")/../.cache}"
DB_PATH="$CACHE_DIR/memory.db"

# Python wrapper for SQLite operations
sqlite_exec() {
    python3 -c "
import sqlite3
import sys
import json

db_path = '$DB_PATH'
query = sys.stdin.read()

conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

try:
    cursor.executescript(query)
    conn.commit()
except sqlite3.Error as e:
    print(f'SQLite error: {e}', file=sys.stderr)
    sys.exit(1)
finally:
    conn.close()
" <<< "$1"
}

# Query with tab-separated results
sqlite_query() {
    python3 -c "
import sqlite3
import sys

db_path = '$DB_PATH'
query = sys.stdin.read()

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    cursor.execute(query)
    for row in cursor.fetchall():
        print('\t'.join(str(col) if col is not None else '' for col in row))
except sqlite3.Error as e:
    print(f'SQLite error: {e}', file=sys.stderr)
    sys.exit(1)
finally:
    conn.close()
" <<< "$1"
}

# Query with single value result
sqlite_scalar() {
    python3 -c "
import sqlite3
import sys

db_path = '$DB_PATH'
query = sys.stdin.read()

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    cursor.execute(query)
    row = cursor.fetchone()
    if row:
        print(row[0] if row[0] is not None else '')
except sqlite3.Error as e:
    print(f'SQLite error: {e}', file=sys.stderr)
    sys.exit(1)
finally:
    conn.close()
" <<< "$1"
}

# Initialize database with schema
init_db() {
    mkdir -p "$CACHE_DIR"
    export DB_PATH

    python3 << 'PYEOF'
import sqlite3
import os

db_path = os.environ.get('DB_PATH', '.cache/memory.db')
cache_dir = os.path.dirname(db_path)
os.makedirs(cache_dir, exist_ok=True)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Main memories table
cursor.execute('''
CREATE TABLE IF NOT EXISTS memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    source_file TEXT,
    line_number INTEGER,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    is_shared INTEGER DEFAULT 0,
    UNIQUE(category, key)
)
''')

cursor.execute('CREATE INDEX IF NOT EXISTS idx_memories_category ON memories(category)')
cursor.execute('CREATE INDEX IF NOT EXISTS idx_memories_key ON memories(key)')

# Try FTS5, fall back to FTS4, then no FTS
fts_created = False
for fts_version in ['fts5', 'fts4']:
    try:
        cursor.execute(f'''
        CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING {fts_version}(
            key,
            value,
            content='memories',
            content_rowid='id'
        )
        ''')
        fts_created = True
        import sys
        print(f'Using {fts_version.upper()} for full-text search', file=sys.stderr)
        break
    except sqlite3.OperationalError:
        continue

if fts_created:
    # Triggers to keep FTS in sync
    cursor.execute('''
    CREATE TRIGGER IF NOT EXISTS memories_ai AFTER INSERT ON memories BEGIN
        INSERT INTO memories_fts(rowid, key, value) VALUES (new.id, new.key, new.value);
    END
    ''')
    cursor.execute('''
    CREATE TRIGGER IF NOT EXISTS memories_ad AFTER DELETE ON memories BEGIN
        INSERT INTO memories_fts(memories_fts, rowid, key, value) VALUES('delete', old.id, old.key, old.value);
    END
    ''')
    cursor.execute('''
    CREATE TRIGGER IF NOT EXISTS memories_au AFTER UPDATE ON memories BEGIN
        INSERT INTO memories_fts(memories_fts, rowid, key, value) VALUES('delete', old.id, old.key, old.value);
        INSERT INTO memories_fts(rowid, key, value) VALUES (new.id, new.key, new.value);
    END
    ''')

# Sync metadata table
cursor.execute('''
CREATE TABLE IF NOT EXISTS sync_status (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    last_sync TEXT,
    files_synced INTEGER DEFAULT 0
)
''')
cursor.execute('INSERT OR IGNORE INTO sync_status (id, last_sync, files_synced) VALUES (1, NULL, 0)')

conn.commit()
conn.close()
PYEOF
}

# Check if database exists and is initialized
db_exists() {
    [[ -f "$DB_PATH" ]] && python3 -c "
import sqlite3
import sys
try:
    conn = sqlite3.connect('$DB_PATH')
    conn.execute('SELECT 1 FROM memories LIMIT 1')
    conn.close()
except:
    sys.exit(1)
"
}

# Insert or update a memory entry
db_upsert_memory() {
    local category="$1"
    local key="$2"
    local value="$3"
    local source_file="${4:-}"
    local line_number="${5:-}"

    python3 << PYEOF
import sqlite3
import os

db_path = os.environ.get('DB_PATH', '$DB_PATH')
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

cursor.execute('''
INSERT INTO memories (category, key, value, source_file, line_number, created_at, updated_at)
VALUES (?, ?, ?, ?, ?, datetime('now'), datetime('now'))
ON CONFLICT(category, key) DO UPDATE SET
    value = excluded.value,
    source_file = excluded.source_file,
    line_number = excluded.line_number,
    updated_at = datetime('now')
''', (
    '''$category''',
    '''$key''',
    '''$value''',
    '''$source_file''' if '''$source_file''' else None,
    $([[ -n "$line_number" ]] && echo "$line_number" || echo "None")
))

conn.commit()
conn.close()
PYEOF
}

# Search memories using FTS
db_search() {
    local query="$1"
    local categories="${2:-}"
    local limit="${3:-10}"

    python3 << PYEOF
import sqlite3
import sys

db_path = '$DB_PATH'
query = '''$query'''
categories = '''$categories'''.split(',') if '''$categories''' else []
limit = int('$limit')

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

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
    else:
        # Fallback to LIKE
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

    for row in cursor.fetchall():
        print('\t'.join(str(col) if col is not None else '' for col in row))

except sqlite3.OperationalError as e:
    # FTS match failed, try LIKE fallback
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
    for row in cursor.fetchall():
        print('\t'.join(str(col) if col is not None else '' for col in row))

finally:
    conn.close()
PYEOF
}

# Delete a memory entry
db_delete_memory() {
    local category="$1"
    local key="$2"

    python3 << PYEOF
import sqlite3

db_path = '$DB_PATH'
conn = sqlite3.connect(db_path)
cursor = conn.cursor()
cursor.execute('DELETE FROM memories WHERE category = ? AND key = ?', ('''$category''', '''$key'''))
conn.commit()
conn.close()
PYEOF
}

# Get memory statistics
db_stats() {
    sqlite_query "SELECT category, COUNT(*) as count FROM memories GROUP BY category ORDER BY category"
}

# Get total count
db_total_count() {
    sqlite_scalar "SELECT COUNT(*) FROM memories"
}

# Get sync status
db_sync_status() {
    sqlite_query "SELECT last_sync, files_synced FROM sync_status WHERE id = 1"
}

# Update sync status
db_update_sync() {
    local files_synced="$1"
    sqlite_exec "UPDATE sync_status SET last_sync = datetime('now'), files_synced = $files_synced WHERE id = 1"
}

# Query helper for simple queries
db_query() {
    sqlite_query "$1"
}
