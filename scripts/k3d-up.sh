#!/usr/bin/env bash
set -euo pipefail

cluster_name="${CLUSTER_NAME:-meta-workspace}"
namespace="${NAMESPACE:-warren-enterprises-ltd}"

if ! command -v k3d >/dev/null 2>&1; then
  echo "k3d is required but not installed." >&2
  exit 1
fi

if ! k3d cluster list | grep -q "^${cluster_name}\\b"; then
  echo "Creating k3d cluster: ${cluster_name}"
  k3d cluster create "${cluster_name}" \
    --agents 2 \
    --servers 1 \
    -p "5173:5173@loadbalancer" \
    -p "8000:8000@loadbalancer" \
    --registry-create "${cluster_name}-registry:5000"
fi

# Import local images if they exist
for image in "fastapi_template:dev" "react_template:dev"; do
  if docker image inspect "${image}" &>/dev/null; then
    echo "Importing image: ${image}"
    k3d image import "${image}" -c "$cluster_name"
  fi
done

# Wait for cluster to be ready
echo "Waiting for cluster to be ready..."
READY=false
for _ in $(seq 1 30); do
  if kubectl get namespaces >/dev/null 2>&1; then
    READY=true
    break
  fi
  sleep 1
done

if [ "$READY" = false ]; then
  echo "ERROR: Cluster failed to become ready after 30 seconds" >&2
  exit 1
fi

kubectl create namespace "${namespace}" >/dev/null 2>&1 || true

echo "Cluster ${cluster_name} is ready"
echo "  Frontend: http://localhost:5173"
echo "  Backend:  http://localhost:8000"
