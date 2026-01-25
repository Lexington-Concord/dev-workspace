#!/usr/bin/env bash
# Handler: federation_status - Get federation configuration status
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/federation.sh"

echo "=== Federation Status ==="
echo ""

# Load config
config=$(load_federation_config)

if [[ -z "$config" ]] || [[ "$config" == "{}" ]]; then
    echo "Status: Not configured"
    echo ""
    echo "Federation config not found at: $FEDERATION_CONFIG"
    echo ""
    echo "To enable federation, create the config file:"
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

# Parse config with Python
python3 << PYEOF
import json
import os

config_path = os.path.expanduser('$FEDERATION_CONFIG')

with open(config_path) as f:
    config = json.load(f)

enabled = config.get('enabled', False)
port = config.get('listen_port', 9876)
peers = config.get('peers', [])
sharing = config.get('sharing', {})

print(f"Status: {'Enabled' if enabled else 'Disabled'}")
print(f"Config: {config_path}")
print(f"Listen Port: {port}")
print()

print("--- Peers ---")
if peers:
    for peer in peers:
        name = peer.get('name', 'unnamed')
        url = peer.get('url', 'no-url')
        direction = peer.get('sync_direction', 'pull')
        categories = ', '.join(peer.get('categories', ['all']))
        print(f"  {name}")
        print(f"    URL: {url}")
        print(f"    Direction: {direction}")
        print(f"    Categories: {categories}")
        print()
else:
    print("  No peers configured")
print()

print("--- Sharing Policy ---")
default = sharing.get('default', 'private')
print(f"  Default: {default}")
print()
cat_policies = sharing.get('categories', {})
if cat_policies:
    print("  Category Overrides:")
    for cat, policy in sorted(cat_policies.items()):
        print(f"    {cat}: {policy}")
else:
    print("  No category overrides")
print()

print("--- Summary ---")
shared_cats = [cat for cat, policy in cat_policies.items() if policy == 'shared']
print(f"  Shared categories: {', '.join(shared_cats) if shared_cats else 'none'}")
print(f"  Configured peers: {len(peers)}")
pull_peers = [p for p in peers if p.get('sync_direction', 'pull') in ('pull', 'both')]
print(f"  Pull-enabled peers: {len(pull_peers)}")
PYEOF
