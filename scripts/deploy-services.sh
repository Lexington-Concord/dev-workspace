#!/usr/bin/env bash
set -euo pipefail

# Deploy services from services.yaml registry
# Called by devspace.yaml pipelines to deploy all enabled services

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
SERVICES_FILE="$ROOT_DIR/services.yaml"

# Check for yq (YAML parser)
if ! command -v yq &> /dev/null; then
  echo "ERROR: yq is required but not installed." >&2
  echo "  Install via: brew install yq (macOS) or pip install yq" >&2
  exit 1
fi

if [ ! -f "$SERVICES_FILE" ]; then
  echo "ERROR: services.yaml not found at $SERVICES_FILE" >&2
  exit 1
fi

# Get list of enabled services
enabled_services=$(yq -r '.services | to_entries[] | select(.value.enabled == true) | .key' "$SERVICES_FILE")

if [ -z "$enabled_services" ]; then
  echo "No enabled services found in services.yaml"
  exit 0
fi

echo "Deploying services from registry..."

# Deploy each enabled service
for service_name in $enabled_services; do
  service_path=$(yq -r ".services[\"$service_name\"].path" "$SERVICES_FILE")
  service_type=$(yq -r ".services[\"$service_name\"].type" "$SERVICES_FILE")
  service_database=$(yq -r ".services[\"$service_name\"].database // \"\"" "$SERVICES_FILE")

  full_path="$ROOT_DIR/$service_path"

  if [ ! -d "$full_path" ]; then
    echo "WARNING: Service path does not exist: $full_path (skipping $service_name)"
    continue
  fi

  if [ ! -f "$full_path/devspace.yaml" ]; then
    echo "WARNING: No devspace.yaml found in $full_path (skipping $service_name)"
    continue
  fi

  echo "----------------------------------------"
  echo "Deploying: $service_name ($service_type)"
  echo "  Path: $service_path"
  [ -n "$service_database" ] && echo "  Database: $service_database"
  echo "----------------------------------------"

  # Build common vars to pass
  DEVSPACE_VARS=(
    "NAMESPACE=${NAMESPACE:-warren-enterprises-ltd}"
    "CLUSTER_NAME=${CLUSTER_NAME:-meta-workspace}"
    "ENVIRONMENT=${ENVIRONMENT:-dev}"
  )

  # Add backend-specific vars
  if [ "$service_type" = "backend" ]; then
    DEVSPACE_VARS+=(
      "POSTGRES_USER=${POSTGRES_USER:-app}"
      "POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-}"
      "POSTGRES_DB=${service_database:-app}"
      "IMAGE_TAG=${IMAGE_TAG:-dev}"
      "LOG_LEVEL=${LOG_LEVEL:-info}"
    )
  fi

  # Add frontend-specific vars
  if [ "$service_type" = "frontend" ]; then
    DEVSPACE_VARS+=(
      "ROOT_DOMAIN=${ROOT_DOMAIN:-mwarren.dev}"
      "IMAGE_TAG=${IMAGE_TAG:-dev}"
    )
  fi

  # Build --var flags
  VAR_FLAGS=""
  for var in "${DEVSPACE_VARS[@]}"; do
    VAR_FLAGS="$VAR_FLAGS --var $var"
  done

  # Deploy the service as a dependency
  # The service's devspace.yaml should detect it's running as dependency
  # and skip cluster creation
  (
    cd "$full_path"
    eval "devspace deploy $VAR_FLAGS"
  )

  echo "✓ Deployed: $service_name"
done

echo ""
echo "All enabled services deployed successfully"
