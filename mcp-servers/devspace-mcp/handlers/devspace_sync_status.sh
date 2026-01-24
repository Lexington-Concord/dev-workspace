#!/usr/bin/env bash
# Handler: devspace_sync_status - Get DevSpace sync and port-forward status
set -euo pipefail

echo "=== DevSpace Sync Status ==="
echo ""

# Check if devspace dev is running
if pgrep -f "devspace dev" > /dev/null 2>&1; then
    echo "DevSpace dev mode: RUNNING"
else
    echo "DevSpace dev mode: NOT RUNNING"
    echo ""
    echo "Note: Sync and port-forward only work when 'devspace dev' is active."
    exit 0
fi

echo ""
echo "=== Port Forwards ==="
# Check for kubectl port-forward processes
if pgrep -f "kubectl.*port-forward" > /dev/null 2>&1; then
    ps aux | grep "[k]ubectl.*port-forward" | awk '{print $NF}'
else
    echo "No active kubectl port-forwards"
fi

echo ""
echo "=== Active Syncs ==="
# DevSpace status shows sync info
devspace status 2>&1 || echo "Unable to get devspace status"
