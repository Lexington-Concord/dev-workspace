#!/usr/bin/env bash
# Handler: kubectl_get - Get Kubernetes resources (fallback for raw k8s queries)
set -euo pipefail

NAMESPACE="${NAMESPACE:-warren-enterprises-ltd}"
ARGS="$1"

resource=$(echo "$ARGS" | jq -r '.resource // empty')
name=$(echo "$ARGS" | jq -r '.name // empty')
output=$(echo "$ARGS" | jq -r '.output // "wide"')

if [[ -z "$resource" ]]; then
    echo "Error: resource is required"
    exit 1
fi

# Validate resource type
allowed_resources=("pods" "services" "deployments" "configmaps" "secrets" "events" "statefulsets" "pvc" "pv" "ingress")
valid=false
for r in "${allowed_resources[@]}"; do
    if [[ "$resource" == "$r" ]]; then
        valid=true
        break
    fi
done

if [[ "$valid" != "true" ]]; then
    echo "Error: Invalid resource type. Allowed: ${allowed_resources[*]}"
    exit 1
fi

# Validate output format
if [[ "$output" != "wide" && "$output" != "yaml" && "$output" != "json" ]]; then
    echo "Error: Invalid output format. Allowed: wide, yaml, json"
    exit 1
fi

echo "=== kubectl get $resource ==="
echo ""

if [[ -n "$name" && "$name" != "null" ]]; then
    kubectl get "$resource" "$name" -n "$NAMESPACE" -o "$output" 2>&1
else
    kubectl get "$resource" -n "$NAMESPACE" -o "$output" 2>&1
fi
