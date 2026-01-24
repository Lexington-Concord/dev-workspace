#!/usr/bin/env bash
# Handler: cluster_rebuild - Full cluster rebuild
set -euo pipefail

ARGS="$1"

confirm=$(echo "$ARGS" | jq -r '.confirm // false')

if [[ "$confirm" != "true" ]]; then
    echo "Error: You must set confirm=true to rebuild the cluster"
    echo ""
    echo "This will:"
    echo "  1. Delete the k3d cluster completely"
    echo "  2. Recreate the cluster from scratch"
    echo "  3. Rebuild and deploy all services"
    echo ""
    echo "All in-cluster data (including database) will be lost."
    exit 1
fi

echo "=== Full Cluster Rebuild ==="
echo ""

# Change to workspace directory
cd /home/matthew/workspace/meta-work

echo "Step 1: Tearing down k3d cluster..."
bash scripts/k3d-down.sh 2>&1 || echo "Cluster may not have been running"

echo ""
echo "Step 2: Starting fresh cluster with devspace dev..."
echo "(This will build images and deploy all services)"
echo ""

# Run devspace dev in background and capture output
# Note: This starts the dev mode which includes port-forwards and sync
devspace dev --force-build 2>&1 &
DEVSPACE_PID=$!

# Wait a bit and check if it's running
sleep 10

if kill -0 $DEVSPACE_PID 2>/dev/null; then
    echo ""
    echo "Cluster rebuild initiated successfully!"
    echo "DevSpace dev is running in the background (PID: $DEVSPACE_PID)"
    echo ""
    echo "Use 'devspace_status' to check when pods are ready."
else
    echo "Warning: DevSpace process may have exited"
    echo "Check 'devspace dev' manually if needed"
fi
