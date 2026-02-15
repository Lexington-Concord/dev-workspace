#!/usr/bin/env bash
set -euo pipefail

# Validate a service's structure and configuration
# Usage: ./scripts/validate-service.sh <service-name>
#
# Checks:
#   1. Service directory exists with required files
#   2. Service is registered in services.yaml
#   3. Configuration values are valid

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
SERVICES_FILE="$ROOT_DIR/services.yaml"

# Parse arguments
SERVICE_NAME="${1:-}"

if [ -z "$SERVICE_NAME" ]; then
  echo "Usage: $0 <service-name>" >&2
  exit 1
fi

if ! command -v yq &> /dev/null; then
  echo "ERROR: yq is required. Install via: brew install yq" >&2
  exit 1
fi

echo "Validating service: $SERVICE_NAME"
echo "========================================"

errors=0
warnings=0

# Check if service exists in registry
if ! yq -e ".services[\"$SERVICE_NAME\"]" "$SERVICES_FILE" &>/dev/null; then
  echo "❌ Service not found in services.yaml"
  ((errors++))
else
  echo "✅ Service registered in services.yaml"

  # Get service config
  SERVICE_TYPE=$(yq -r ".services[\"$SERVICE_NAME\"].type" "$SERVICES_FILE")
  SERVICE_PATH=$(yq -r ".services[\"$SERVICE_NAME\"].path" "$SERVICES_FILE")
  DEV_PORT=$(yq -r ".services[\"$SERVICE_NAME\"].dev_port" "$SERVICES_FILE")
  ENABLED=$(yq -r ".services[\"$SERVICE_NAME\"].enabled" "$SERVICES_FILE")
  DATABASE=$(yq -r ".services[\"$SERVICE_NAME\"].database // \"\"" "$SERVICES_FILE")

  echo "  Type: $SERVICE_TYPE"
  echo "  Path: $SERVICE_PATH"
  echo "  Port: $DEV_PORT"
  echo "  Enabled: $ENABLED"
  [ -n "$DATABASE" ] && echo "  Database: $DATABASE"
fi

# Resolve full path
FULL_PATH="$ROOT_DIR/services/$SERVICE_NAME"
if [ -n "${SERVICE_PATH:-}" ] && [[ "$SERVICE_PATH" != ./services/* ]]; then
  # Handle paths like ./fastapi-template
  FULL_PATH="$ROOT_DIR/${SERVICE_PATH#./}"
fi

echo ""
echo "Checking directory structure..."

# Check directory exists
if [ ! -d "$FULL_PATH" ]; then
  echo "❌ Service directory not found: $FULL_PATH"
  ((errors++))
else
  echo "✅ Service directory exists: $FULL_PATH"

  # Check for type-specific required files
  if [ "${SERVICE_TYPE:-}" = "backend" ]; then
    required_files=("Dockerfile" "pyproject.toml")
    optional_files=("devspace.yaml" "alembic.ini" "CLAUDE.md")
  elif [ "${SERVICE_TYPE:-}" = "frontend" ]; then
    required_files=("package.json")
    optional_files=("devspace.yaml" "docker/Dockerfile" "CLAUDE.md")
  elif [ "${SERVICE_TYPE:-}" = "mobile" ]; then
    required_files=("package.json" "app.json")
    optional_files=("CLAUDE.md" "README.md")
  else
    required_files=()
    optional_files=()
  fi

  # Check required files
  for file in "${required_files[@]}"; do
    if [ -f "$FULL_PATH/$file" ]; then
      echo "✅ Required file exists: $file"
    else
      echo "❌ Required file missing: $file"
      ((errors++))
    fi
  done

  # Check optional files
  for file in "${optional_files[@]}"; do
    if [ -f "$FULL_PATH/$file" ]; then
      echo "✅ Optional file exists: $file"
    else
      echo "⚠️  Optional file missing: $file"
      ((warnings++))
    fi
  done
fi

echo ""
echo "Checking configuration validity..."

# Validate port range
if [ -n "${DEV_PORT:-}" ]; then
  if [ "$DEV_PORT" -ge 1024 ] && [ "$DEV_PORT" -le 65535 ]; then
    echo "✅ Port $DEV_PORT is in valid range (1024-65535)"
  else
    echo "❌ Port $DEV_PORT is outside valid range (1024-65535)"
    ((errors++))
  fi

  # Check for port conflicts
  conflicting=$(yq -r ".services | to_entries[] | select(.key != \"$SERVICE_NAME\" and .value.dev_port == $DEV_PORT) | .key" "$SERVICES_FILE")
  if [ -n "$conflicting" ]; then
    echo "⚠️  Port $DEV_PORT conflicts with: $conflicting"
    ((warnings++))
  fi
fi

# Validate service type
if [ -n "${SERVICE_TYPE:-}" ]; then
  case "$SERVICE_TYPE" in
    backend|frontend|worker|library|cli|mobile)
      echo "✅ Service type '$SERVICE_TYPE' is valid"
      ;;
    *)
      echo "❌ Unknown service type: $SERVICE_TYPE"
      ((errors++))
      ;;
  esac
fi

# Check if services-generated.yaml includes this service (if enabled)
# Mobile services are not deployed to Kubernetes, skip this check
if [ "${ENABLED:-}" = "true" ] && [ "${SERVICE_TYPE:-}" != "mobile" ]; then
  GENERATED_FILE="$ROOT_DIR/services-generated.yaml"
  if [ -f "$GENERATED_FILE" ]; then
    if grep -q "^  ${SERVICE_NAME}:" "$GENERATED_FILE"; then
      echo "✅ Service included in services-generated.yaml"
    else
      echo "⚠️  Service not in services-generated.yaml (run generate-service-config.sh)"
      ((warnings++))
    fi
  else
    echo "⚠️  services-generated.yaml not found (run generate-service-config.sh)"
    ((warnings++))
  fi
fi

echo ""
echo "========================================"
echo "Validation Summary"
echo "========================================"
echo "  Errors:   $errors"
echo "  Warnings: $warnings"
echo ""

if [ "$errors" -gt 0 ]; then
  echo "❌ Validation FAILED"
  exit 1
elif [ "$warnings" -gt 0 ]; then
  echo "⚠️  Validation PASSED with warnings"
  exit 0
else
  echo "✅ Validation PASSED"
  exit 0
fi
