#!/usr/bin/env bash
set -euo pipefail

# Add a new service from template
# Usage: ./scripts/add-service.sh <service-name> [backend|frontend] [--port <port>] [--local]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
SERVICES_FILE="$ROOT_DIR/services.yaml"
SERVICES_DIR="$ROOT_DIR/services"

# Template sources - use released templates from GitHub by default
BACKEND_TEMPLATE_REPO="gh:mattwwarren/fastapi-template"
FRONTEND_TEMPLATE_REPO="gh:mattwwarren/react-template"
MOBILE_TEMPLATE_REPO="gh:mattwwarren/mobile-template"
WORKER_TEMPLATE_REPO="gh:mattwwarren/worker-template"
TEMPLATE_REF="copier"  # Branch with properly escaped templates

# Parse arguments
SERVICE_NAME=""
SERVICE_TYPE="backend"
DEV_PORT=""
USE_LOCAL=""

while [[ $# -gt 0 ]]; do
  case $1 in
    --port)
      DEV_PORT="$2"
      shift 2
      ;;
    --local)
      USE_LOCAL="true"
      shift
      ;;
    backend|frontend|mobile|worker)
      SERVICE_TYPE="$1"
      shift
      ;;
    -h|--help)
      echo "Usage: $0 <service-name> [backend|frontend|mobile|worker] [--port <port>] [--local]"
      echo ""
      echo "Arguments:"
      echo "  service-name                      Name of the service (e.g., user-service)"
      echo "  backend|frontend|mobile|worker    Type of service (default: backend)"
      echo "  --port <port>     Dev port for local port forwarding"
      echo "  --local           Use local template (for template development only)"
      echo ""
      echo "By default, uses released templates from GitHub (copier branch)."
      echo "Use --local only when developing/testing template changes."
      echo ""
      echo "Examples:"
      echo "  $0 user-service backend --port 8001"
      echo "  $0 admin-ui frontend --port 5174"
      echo "  $0 my-app mobile --port 8081"
      echo "  $0 test-svc backend --local  # For template development"
      exit 0
      ;;
    *)
      if [ -z "$SERVICE_NAME" ]; then
        SERVICE_NAME="$1"
      else
        echo "ERROR: Unknown argument: $1" >&2
        exit 1
      fi
      shift
      ;;
  esac
done

if [ -z "$SERVICE_NAME" ]; then
  echo "ERROR: Service name required" >&2
  echo "Usage: $0 <service-name> [backend|frontend|mobile] [--port <port>]" >&2
  exit 1
fi

# Validate service name (RFC 1123 DNS label)
if [[ ! "$SERVICE_NAME" =~ ^[a-z0-9][a-z0-9-]*[a-z0-9]$|^[a-z0-9]$ ]]; then
  echo "ERROR: Invalid service name '$SERVICE_NAME'" >&2
  echo "  Must contain only lowercase letters, numbers, and hyphens." >&2
  echo "  Must start and end with alphanumeric character." >&2
  exit 1
fi

# Check for required tools
if ! command -v yq &> /dev/null; then
  echo "ERROR: yq is required but not installed." >&2
  echo "  Install via: brew install yq (macOS) or pip install yq" >&2
  exit 1
fi

if ! command -v copier &> /dev/null; then
  echo "ERROR: copier is required but not installed." >&2
  echo "  Install via: pip install copier" >&2
  exit 1
fi

# Check if service already exists
SERVICE_PATH="$SERVICES_DIR/$SERVICE_NAME"
if [ -d "$SERVICE_PATH" ]; then
  echo "ERROR: Service directory already exists: $SERVICE_PATH" >&2
  exit 1
fi

# Check if service already in registry
if yq -e ".services[\"$SERVICE_NAME\"]" "$SERVICES_FILE" &>/dev/null; then
  echo "ERROR: Service already exists in services.yaml: $SERVICE_NAME" >&2
  exit 1
fi

# Determine template source
if [ "$SERVICE_TYPE" = "backend" ]; then
  TEMPLATE_REPO="$BACKEND_TEMPLATE_REPO"
  LOCAL_TEMPLATE_DIR="$ROOT_DIR/fastapi-template"
  DEFAULT_PORT=8000
elif [ "$SERVICE_TYPE" = "mobile" ]; then
  TEMPLATE_REPO="$MOBILE_TEMPLATE_REPO"
  LOCAL_TEMPLATE_DIR="$ROOT_DIR/mobile-template"
  DEFAULT_PORT=8081
elif [ "$SERVICE_TYPE" = "worker" ]; then
  TEMPLATE_REPO="$WORKER_TEMPLATE_REPO"
  LOCAL_TEMPLATE_DIR="$ROOT_DIR/worker-template"
  DEFAULT_PORT=8080
else
  TEMPLATE_REPO="$FRONTEND_TEMPLATE_REPO"
  LOCAL_TEMPLATE_DIR="$ROOT_DIR/react-template"
  DEFAULT_PORT=5173
fi

# Determine template path based on --local flag
if [ -n "$USE_LOCAL" ]; then
  # Local mode: run templatize.sh to create properly escaped template
  if [ ! -d "$LOCAL_TEMPLATE_DIR" ]; then
    echo "ERROR: Local template not found: $LOCAL_TEMPLATE_DIR" >&2
    exit 1
  fi

  TEMPLATIZE_SCRIPT="$LOCAL_TEMPLATE_DIR/scripts/templatize.sh"
  if [ ! -x "$TEMPLATIZE_SCRIPT" ]; then
    echo "ERROR: templatize.sh not found or not executable: $TEMPLATIZE_SCRIPT" >&2
    exit 1
  fi

  TEMPLATIZED_DIR="$LOCAL_TEMPLATE_DIR/.templatized"
  echo "Running templatize.sh to prepare local template..."
  "$TEMPLATIZE_SCRIPT" "$TEMPLATIZED_DIR" >/dev/null

  TEMPLATE_SOURCE="$TEMPLATIZED_DIR"
  echo "  Using local templatized template: $TEMPLATE_SOURCE"
else
  # Default: use released template from GitHub
  TEMPLATE_SOURCE="$TEMPLATE_REPO"
  echo "  Using released template: $TEMPLATE_SOURCE (ref: $TEMPLATE_REF)"
fi

# Find next available port if not specified
if [ -z "$DEV_PORT" ]; then
  # Get all used ports from services.yaml
  used_ports=$(yq -r '.services[].dev_port // empty' "$SERVICES_FILE" | sort -n)

  # Find next available port starting from default
  DEV_PORT=$DEFAULT_PORT
  while echo "$used_ports" | grep -q "^$DEV_PORT$"; do
    DEV_PORT=$((DEV_PORT + 1))
  done
fi

echo "========================================"
echo "Creating new $SERVICE_TYPE service"
echo "========================================"
echo "  Name:     $SERVICE_NAME"
echo "  Type:     $SERVICE_TYPE"
echo "  Path:     ./services/$SERVICE_NAME"
echo "  Port:     $DEV_PORT"
[ "$SERVICE_TYPE" = "backend" ] || [ "$SERVICE_TYPE" = "worker" ] && echo "  Database: ${SERVICE_NAME//-/_}"
echo "========================================"
echo ""

# Create service directory
mkdir -p "$SERVICES_DIR"

# Generate service from template using copier
echo "Generating service from template..."

# Build copier arguments
COPIER_ARGS=(
  --data "project_name=$SERVICE_NAME"
  --data "project_slug=${SERVICE_NAME//-/_}"  # Convert hyphens to underscores for Python package
  --data "port=$DEV_PORT"
  --defaults  # Accept defaults for other options
  --trust     # Trust template tasks
)

# Add --vcs-ref for GitHub templates (not needed for local paths)
if [ -z "$USE_LOCAL" ]; then
  COPIER_ARGS+=(--vcs-ref "$TEMPLATE_REF")
fi

copier copy "$TEMPLATE_SOURCE" "$SERVICE_PATH" "${COPIER_ARGS[@]}"

# Convert service name to database name (replace hyphens with underscores)
DB_NAME="${SERVICE_NAME//-/_}"

# Add service to registry
echo ""
echo "Adding to services.yaml..."

if [ "$SERVICE_TYPE" = "backend" ]; then
  yq -i ".services[\"$SERVICE_NAME\"] = {
    \"path\": \"./services/$SERVICE_NAME\",
    \"type\": \"backend\",
    \"hostname\": \"$SERVICE_NAME\",
    \"dev_port\": $DEV_PORT,
    \"database\": \"$DB_NAME\",
    \"enabled\": true
  }" "$SERVICES_FILE"
elif [ "$SERVICE_TYPE" = "mobile" ]; then
  yq -i ".services[\"$SERVICE_NAME\"] = {
    \"path\": \"./services/$SERVICE_NAME\",
    \"type\": \"mobile\",
    \"dev_port\": $DEV_PORT,
    \"enabled\": true
  }" "$SERVICES_FILE"
elif [ "$SERVICE_TYPE" = "worker" ]; then
  yq -i ".services[\"$SERVICE_NAME\"] = {
    \"path\": \"./services/$SERVICE_NAME\",
    \"type\": \"worker\",
    \"dev_port\": $DEV_PORT,
    \"database\": \"$DB_NAME\",
    \"enabled\": true
  }" "$SERVICES_FILE"
else
  yq -i ".services[\"$SERVICE_NAME\"] = {
    \"path\": \"./services/$SERVICE_NAME\",
    \"type\": \"frontend\",
    \"hostname\": \"$SERVICE_NAME\",
    \"dev_port\": $DEV_PORT,
    \"enabled\": true
  }" "$SERVICES_FILE"
fi

# Regenerate DevSpace configuration
echo ""
echo "Regenerating DevSpace configuration..."
if [ -x "$SCRIPT_DIR/generate-service-config.sh" ]; then
  "$SCRIPT_DIR/generate-service-config.sh"
else
  echo "  ⚠ generate-service-config.sh not found or not executable"
  echo "    Run manually: ./scripts/generate-service-config.sh"
fi

echo ""
echo "========================================"
echo "✓ Service created successfully!"
echo "========================================"
echo ""
echo "Next steps:"
echo ""
echo "  1. Review and customize the generated service:"
echo "     cd services/$SERVICE_NAME"
echo ""
if [ "$SERVICE_TYPE" = "mobile" ]; then
  echo "  2. Install dependencies and start Expo dev server:"
  echo "     cd services/$SERVICE_NAME && npm install && npx expo start"
  echo ""
  echo "  Note: Mobile services are not deployed to Kubernetes."
  echo "  They run locally via Expo and deploy to app stores."
  echo ""
else
  echo "  2. Start all services (recommended):"
  echo "     cd $ROOT_DIR && devspace dev"
  echo ""
  echo "  3. Or start this service in isolation:"
  echo "     cd services/$SERVICE_NAME && devspace dev"
  echo ""
  echo "  4. Access via Traefik:"
  echo "     https://$SERVICE_NAME.\${ROOT_DOMAIN}"
  echo ""
  echo "  5. Or via direct port:"
  echo "     http://localhost:$DEV_PORT"
  echo ""
  if [ "$SERVICE_TYPE" = "backend" ]; then
    echo "  For backend services, create database after devspace dev is running:"
    echo "     kubectl exec -it postgres -- createdb $DB_NAME"
    echo "     devspace run alembic-upgrade"
    echo ""
  fi
  if [ "$SERVICE_TYPE" = "worker" ]; then
    echo "  For worker services, ensure RabbitMQ and Redis are running."
    echo "     See devspace.yaml for infrastructure setup."
    echo ""
  fi
fi
