#!/usr/bin/env bash
set -euo pipefail

cluster_name="${CLUSTER_NAME:-meta-workspace}"

if ! command -v k3d >/dev/null 2>&1; then
  echo "k3d is required but not installed." >&2
  exit 1
fi

if k3d cluster list | grep -q "^${cluster_name}\\b"; then
  echo "Deleting k3d cluster: ${cluster_name}"
  k3d cluster delete "${cluster_name}"
  echo "Cluster deleted successfully"
else
  echo "Cluster ${cluster_name} does not exist"
fi
