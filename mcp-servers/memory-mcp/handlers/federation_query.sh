#!/usr/bin/env bash
# Handler: federation_query - Search memories across federated peers
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"
source "$SCRIPT_DIR/lib/sqlite.sh"
source "$SCRIPT_DIR/lib/federation.sh"

# Parse arguments
ARGS="$1"
query=$(echo "$ARGS" | jq -r '.query // empty')
peers=$(echo "$ARGS" | jq -r '.peers // [] | join(",")')
categories=$(echo "$ARGS" | jq -r '.categories // [] | join(",")')
limit=$(echo "$ARGS" | jq -r '.limit // 10')

# Validate query
if [[ -z "$query" ]]; then
    echo "Error: query is required"
    exit 1
fi

echo "=== Federated Memory Search ==="
echo ""
echo "Query: $query"
if [[ -n "$categories" ]]; then
    echo "Categories: $categories"
fi
if [[ -n "$peers" ]]; then
    echo "Peers: $peers"
fi
echo ""

# Check federation status
if [[ "$(is_federation_enabled)" != "true" ]]; then
    echo "Federation is disabled."
    echo ""
    echo "To enable federation:"
    echo "1. Create/edit ~/.claude/federation.json"
    echo "2. Set \"enabled\": true"
    echo "3. Configure peers and sharing policies"
    echo ""
    echo "Example config:"
    cat << 'EOF'
{
  "enabled": true,
  "listen_port": 9876,
  "peers": [
    {
      "name": "team-workspace",
      "url": "http://192.168.1.50:9876",
      "categories": ["patterns", "commands"],
      "sync_direction": "pull"
    }
  ],
  "sharing": {
    "default": "private",
    "categories": {
      "patterns": "shared",
      "commands": "shared"
    }
  }
}
EOF
    exit 0
fi

echo "--- Querying Federated Peers ---"
echo ""

# Query each peer
export DB_PATH FEDERATION_CONFIG
python3 << PYEOF
import json
import os
import sys
import urllib.request
import urllib.parse
import urllib.error

config_path = os.path.expanduser('$FEDERATION_CONFIG')
query = '''$query'''
requested_peers = [p for p in '''$peers'''.split(',') if p]
categories = '''$categories'''
limit = int('$limit')

# Load config
config = {}
if os.path.exists(config_path):
    with open(config_path) as f:
        config = json.load(f)

peers = config.get('peers', [])

if not peers:
    print("No peers configured.")
    sys.exit(0)

# Filter peers if specific ones requested
if requested_peers:
    peers = [p for p in peers if p['name'] in requested_peers]

if not peers:
    print(f"No matching peers found for: {', '.join(requested_peers)}")
    sys.exit(0)

total_results = 0

for peer in peers:
    name = peer['name']
    url = peer['url']
    direction = peer.get('sync_direction', 'pull')

    # Skip push-only peers
    if direction == 'push':
        print(f"[{name}] Skipped (push-only peer)")
        continue

    # Build query URL
    params = {'q': query}
    if categories:
        params['categories'] = categories

    search_url = f"{url}/v1/memory/search?{urllib.parse.urlencode(params)}"

    print(f"[{name}] Querying {url}...")

    try:
        req = urllib.request.Request(search_url, headers={'Accept': 'application/json'})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())

            results = data.get('results', [])
            if results:
                print(f"  Found {len(results)} result(s):")
                for i, r in enumerate(results[:limit], 1):
                    cat = r.get('category', 'unknown')
                    key = r.get('key', 'unknown')
                    value = r.get('value', '')[:200]
                    print(f"    [{i}] [{cat}] {key}")
                    print(f"        {value}...")
                total_results += len(results)
            else:
                print("  No results")

    except urllib.error.URLError as e:
        print(f"  Error: Connection failed - {e.reason}")
    except Exception as e:
        print(f"  Error: {e}")

    print()

print("---")
print(f"Total: {total_results} result(s) from {len(peers)} peer(s)")
PYEOF
