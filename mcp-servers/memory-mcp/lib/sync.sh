#!/usr/bin/env bash
# Sync utilities for Memory MCP server - syncs markdown files to SQLite

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/sqlite.sh"
source "$SCRIPT_DIR/security.sh"

MEMORY_DIR="${MEMORY_DIR:-.claude/domain}"

# Sync all markdown files to SQLite using Python
sync_all() {
    local memory_dir="${1:-$MEMORY_DIR}"

    # Initialize DB if needed
    if ! db_exists; then
        init_db
    fi

    export DB_PATH
    python3 << PYEOF
import sqlite3
import os
import re
from pathlib import Path
from datetime import datetime

memory_dir = "$memory_dir"
db_path = os.environ.get('DB_PATH', '$DB_PATH')

# Category mapping
CATEGORY_MAP = {
    'dev-commands': 'commands',
    'template-dev-commands': 'commands',
    'domain-glossary': 'domain',
    'template-domain-glossary': 'domain',
    'database-schema': 'database',
    'template-database-schema': 'database',
    'architecture': 'architecture',
    'template-architecture': 'architecture',
    'common-mistakes': 'mistakes',
    'template-common-mistakes': 'mistakes',
    'patterns': 'patterns',
    'template-patterns': 'patterns',
    'react-template': 'services',
    'fastapi-template': 'services',
}

ALLOWED_CATEGORIES = {'commands', 'domain', 'database', 'architecture', 'mistakes', 'patterns', 'services'}

def parse_markdown(filepath):
    """Parse markdown file and extract ## sections as key-value pairs."""
    entries = []
    current_key = None
    current_value = []
    key_line = 0

    with open(filepath, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            # Check for ## header (section start)
            match = re.match(r'^##\s+(.+)', line)
            if match:
                # Save previous entry if exists
                if current_key and current_value:
                    value = '\n'.join(current_value).strip()
                    if value:
                        entries.append((current_key, value, key_line))

                # Start new entry
                current_key = match.group(1).strip()
                current_value = []
                key_line = line_num
            elif current_key:
                # Accumulate content for current section
                current_value.append(line.rstrip())

    # Save last entry
    if current_key and current_value:
        value = '\n'.join(current_value).strip()
        if value:
            entries.append((current_key, value, key_line))

    return entries

def get_category(filename):
    """Map filename to category."""
    basename = Path(filename).stem
    return CATEGORY_MAP.get(basename, basename)

# Connect to database
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

files_synced = 0
entries_synced = 0

# Process all markdown files
memory_path = Path(memory_dir)
if memory_path.is_dir():
    for md_file in memory_path.glob('*.md'):
        category = get_category(md_file.name)

        if category not in ALLOWED_CATEGORIES:
            continue

        entries = parse_markdown(md_file)
        for key, value, line_num in entries:
            cursor.execute('''
                INSERT INTO memories (category, key, value, source_file, line_number, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, datetime('now'), datetime('now'))
                ON CONFLICT(category, key) DO UPDATE SET
                    value = excluded.value,
                    source_file = excluded.source_file,
                    line_number = excluded.line_number,
                    updated_at = datetime('now')
            ''', (category, key, value, str(md_file), line_num))
            entries_synced += 1

        files_synced += 1

# Update sync status
cursor.execute('UPDATE sync_status SET last_sync = datetime("now"), files_synced = ? WHERE id = 1', (files_synced,))

conn.commit()
conn.close()

print(f"Synced {files_synced} files, {entries_synced} entries to database")
PYEOF
}

# Sync a single file
sync_file() {
    local file="$1"

    if [[ ! -f "$file" ]]; then
        echo "File not found: $file"
        return 1
    fi

    # Initialize DB if needed
    if ! db_exists; then
        init_db
    fi

    export DB_PATH
    python3 << PYEOF
import sqlite3
import os
import re
from pathlib import Path

filepath = "$file"
db_path = os.environ.get('DB_PATH', '$DB_PATH')

# Category mapping
CATEGORY_MAP = {
    'dev-commands': 'commands',
    'domain-glossary': 'domain',
    'database-schema': 'database',
    'architecture': 'architecture',
    'common-mistakes': 'mistakes',
    'patterns': 'patterns',
    'react-template': 'services',
    'fastapi-template': 'services',
}

def parse_markdown(filepath):
    entries = []
    current_key = None
    current_value = []
    key_line = 0

    with open(filepath, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            match = re.match(r'^##\s+(.+)', line)
            if match:
                if current_key and current_value:
                    value = '\n'.join(current_value).strip()
                    if value:
                        entries.append((current_key, value, key_line))
                current_key = match.group(1).strip()
                current_value = []
                key_line = line_num
            elif current_key:
                current_value.append(line.rstrip())

    if current_key and current_value:
        value = '\n'.join(current_value).strip()
        if value:
            entries.append((current_key, value, key_line))

    return entries

basename = Path(filepath).stem
category = CATEGORY_MAP.get(basename, basename)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

entries = parse_markdown(filepath)
for key, value, line_num in entries:
    cursor.execute('''
        INSERT INTO memories (category, key, value, source_file, line_number, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, datetime('now'), datetime('now'))
        ON CONFLICT(category, key) DO UPDATE SET
            value = excluded.value,
            source_file = excluded.source_file,
            line_number = excluded.line_number,
            updated_at = datetime('now')
    ''', (category, key, value, filepath, line_num))

conn.commit()
conn.close()

print(f"Synced {filepath} -> {category}: {len(entries)} entries")
PYEOF
}

# Append entry to markdown file
append_to_markdown() {
    local category="$1"
    local key="$2"
    local value="$3"

    local file
    file=$(get_category_file "$category")

    if [[ -z "$file" ]] || [[ ! -f "$file" ]]; then
        echo "Cannot find markdown file for category: $category"
        return 1
    fi

    # Append with timestamp
    {
        echo ""
        echo "## $key"
        echo ""
        echo "$value"
        echo ""
        echo "_Added: $(date -u +"%Y-%m-%d %H:%M:%S UTC")_"
    } >> "$file"

    echo "Appended to $file"
}
