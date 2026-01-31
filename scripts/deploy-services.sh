#!/usr/bin/env bash
set -euo pipefail

# Deploy all enabled services from services.yaml
# This script is called from devspace pipelines to deploy services
# that are registered in services.yaml.
#
# Usage: ./scripts/deploy-services.sh
#
# The script:
#   1. Reads services.yaml to find enabled services
#   2. Deploys each service using devspace deploy
#
# Note: This assumes infrastructure (postgres, kratos, etc.) is already deployed.
# For full stack deployment, use: devspace deploy (which calls this script)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
SERVICES_FILE="$ROOT_DIR/services.yaml"

if ! command -v yq &> /dev/null; then
  echo "ERROR: yq is required. Install via: brew install yq" >&2
  exit 1
fi

if [ ! -f "$SERVICES_FILE" ]; then
  echo "ERROR: services.yaml not found at $SERVICES_FILE" >&2
  exit 1
fi

echo "Deploying services from services.yaml..."

# Get list of enabled services
enabled_services=$(yq -r '.services | to_entries[] | select(.value.enabled == true) | .key' "$SERVICES_FILE")

if [ -z "$enabled_services" ]; then
  echo "No enabled services found in services.yaml"
  exit 0
fi

# Count services
service_count=$(echo "$enabled_services" | wc -l | tr -d ' ')
echo "Found $service_count enabled service(s)"
echo ""

# Deploy each enabled service
deployed=0
failed=0

while IFS= read -r service; do
  service_type=$(yq -r ".services[\"$service\"].type" "$SERVICES_FILE")
  service_path=$(yq -r ".services[\"$service\"].path" "$SERVICES_FILE")

  echo "Deploying: $service ($service_type)"

  # Check if deployment exists in devspace.yaml
  # Templates (backend-template, frontend-template) are defined in main devspace.yaml
  # Generated services may need their own deployment or use generate-service-config.sh

  if devspace deploy "$service" 2>/dev/null; then
    echo "  ✓ Deployed: $service"
    ((deployed++))
  else
    echo "  ⚠ Warning: Could not deploy $service (may not have a deployment definition)"
    echo "    If this is a new service, ensure devspace.yaml has a deployment for it"
    ((failed++))
  fi
  echo ""
done <<< "$enabled_services"

echo "========================================"
echo "Deployment Summary"
echo "========================================"
echo "  Deployed: $deployed"
echo "  Failed:   $failed"
echo "  Total:    $service_count"
echo ""

if [ "$failed" -gt 0 ]; then
  echo "Some services failed to deploy. Check the output above for details."
  exit 1
fi

echo "All services deployed successfully!"
