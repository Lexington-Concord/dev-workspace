#!/usr/bin/env bash
# Federation utilities for Memory MCP server
# Enables cross-workspace memory sharing via HTTP REST

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/sqlite.sh"

# Federation config location
FEDERATION_CONFIG="${FEDERATION_CONFIG:-$HOME/.claude/federation.json}"

# Load federation config
load_federation_config() {
    if [[ ! -f "$FEDERATION_CONFIG" ]]; then
        echo "{}"
        return 0
    fi

    cat "$FEDERATION_CONFIG"
}

# Check if federation is enabled
is_federation_enabled() {
    local config
    config=$(load_federation_config)
    echo "$config" | python3 -c "
import json
import sys
config = json.load(sys.stdin)
print('true' if config.get('enabled', False) else 'false')
"
}

# Get list of configured peers
get_peers() {
    local config
    config=$(load_federation_config)
    echo "$config" | python3 -c "
import json
import sys
config = json.load(sys.stdin)
peers = config.get('peers', [])
for peer in peers:
    print(f\"{peer['name']}\t{peer['url']}\t{','.join(peer.get('categories', []))}\t{peer.get('sync_direction', 'pull')}\")
"
}

# Get sharing settings for a category
get_sharing_policy() {
    local category="$1"
    local config
    config=$(load_federation_config)
    echo "$config" | python3 -c "
import json
import sys
config = json.load(sys.stdin)
category = '$category'
sharing = config.get('sharing', {})
default_policy = sharing.get('default', 'private')
categories = sharing.get('categories', {})
print(categories.get(category, default_policy))
"
}

# Query a remote peer
query_peer() {
    local peer_url="$1"
    local query="$2"
    local categories="${3:-}"

    local url="$peer_url/v1/memory/search"
    local params="q=$(python3 -c "import urllib.parse; print(urllib.parse.quote('$query'))")"

    if [[ -n "$categories" ]]; then
        params="$params&categories=$categories"
    fi

    # Use curl with timeout
    local response
    response=$(curl -s --max-time 5 "$url?$params" 2>/dev/null)

    if [[ $? -ne 0 ]]; then
        echo "Error: Failed to connect to peer"
        return 1
    fi

    echo "$response"
}

# Query all enabled peers
query_all_peers() {
    local query="$1"
    local categories="${2:-}"

    if [[ "$(is_federation_enabled)" != "true" ]]; then
        echo "Federation is disabled"
        return 1
    fi

    local results=""
    while IFS=$'\t' read -r name url peer_categories direction; do
        [[ -z "$name" ]] && continue
        [[ "$direction" == "push" ]] && continue  # Skip push-only peers

        echo "Querying peer: $name ($url)..." >&2
        local peer_result
        peer_result=$(query_peer "$url" "$query" "$categories")

        if [[ $? -eq 0 ]] && [[ -n "$peer_result" ]]; then
            results="$results"$'\n'"[Peer: $name]"$'\n'"$peer_result"
        fi
    done <<< "$(get_peers)"

    echo "$results"
}

# Get local memories for sharing (respects privacy settings)
get_shareable_memories() {
    local category="${1:-}"

    export DB_PATH
    python3 << PYEOF
import sqlite3
import json
import os

db_path = os.environ.get('DB_PATH', '$DB_PATH')
category_filter = '$category'

# Load federation config
config_path = os.path.expanduser('$FEDERATION_CONFIG')
config = {}
if os.path.exists(config_path):
    with open(config_path) as f:
        config = json.load(f)

sharing = config.get('sharing', {})
default_policy = sharing.get('default', 'private')
category_policies = sharing.get('categories', {})

def is_shareable(cat):
    policy = category_policies.get(cat, default_policy)
    return policy == 'shared'

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

if category_filter:
    cursor.execute('SELECT category, key, value FROM memories WHERE category = ?', (category_filter,))
else:
    cursor.execute('SELECT category, key, value FROM memories')

results = []
for cat, key, value in cursor.fetchall():
    if is_shareable(cat):
        # Check for private marker in content
        if '<!-- private -->' not in value:
            results.append({'category': cat, 'key': key, 'value': value})

conn.close()

print(json.dumps(results, indent=2))
PYEOF
}

# Federation server - simple HTTP endpoint (for external use)
# This is a placeholder - actual server would use Python's http.server or similar
start_federation_server() {
    local port="${1:-9876}"
    echo "Starting federation server on port $port..."
    echo "Note: Federation server requires Python HTTP server implementation"
    echo "Use: python3 $SCRIPT_DIR/../federation_server.py --port $port"
}
