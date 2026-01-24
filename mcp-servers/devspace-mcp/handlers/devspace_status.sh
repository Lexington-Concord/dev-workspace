#!/usr/bin/env bash
# Handler: devspace_status - Get cluster status
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"

echo "=== DevSpace Cluster Status ==="
echo ""
echo "Namespace: $NAMESPACE"
echo ""

echo "=== Pods ==="
kubectl get pods -n "$NAMESPACE" -o wide 2>&1 || echo "Failed to get pods"
echo ""

echo "=== Deployments ==="
kubectl get deployments -n "$NAMESPACE" -o wide 2>&1 || echo "Failed to get deployments"
echo ""

echo "=== Services ==="
kubectl get services -n "$NAMESPACE" -o wide 2>&1 || echo "Failed to get services"
echo ""

echo "=== StatefulSets ==="
kubectl get statefulsets -n "$NAMESPACE" -o wide 2>&1 || echo "No statefulsets found"
