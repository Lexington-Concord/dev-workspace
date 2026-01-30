#!/usr/bin/env bash
set -euo pipefail

# List all services from services.yaml
# Usage: ./scripts/list-services.sh [--enabled|--disabled|--json]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
SERVICES_FILE="$ROOT_DIR/services.yaml"

# Parse arguments
FILTER=""
JSON_OUTPUT=false

while [[ $# -gt 0 ]]; do
  case $1 in
    --enabled)
      FILTER="enabled"
      shift
      ;;
    --disabled)
      FILTER="disabled"
      shift
      ;;
    --json)
      JSON_OUTPUT=true
      shift
      ;;
    -h|--help)
      echo "Usage: $0 [--enabled|--disabled|--json]"
      echo ""
      echo "Options:"
      echo "  --enabled   Show only enabled services"
      echo "  --disabled  Show only disabled services"
      echo "  --json      Output as JSON"
      exit 0
      ;;
    *)
      echo "ERROR: Unknown argument: $1" >&2
      exit 1
      ;;
  esac
done

# Check for yq
if ! command -v yq &> /dev/null; then
  echo "ERROR: yq is required but not installed." >&2
  echo "  Install via: brew install yq (macOS) or pip install yq" >&2
  exit 1
fi

if [ ! -f "$SERVICES_FILE" ]; then
  echo "ERROR: services.yaml not found at $SERVICES_FILE" >&2
  exit 1
fi

# Build filter expression
FILTER_EXPR=""
case "$FILTER" in
  enabled)
    FILTER_EXPR="| select(.value.enabled == true)"
    ;;
  disabled)
    FILTER_EXPR="| select(.value.enabled == false or .value.enabled == null)"
    ;;
esac

if [ "$JSON_OUTPUT" = true ]; then
  # JSON output
  yq -o json ".services | to_entries[] $FILTER_EXPR | {(.key): .value}" "$SERVICES_FILE" | jq -s 'add'
else
  # Human-readable table output
  echo "Services Registry"
  echo "================="
  echo ""
  printf "%-20s %-10s %-8s %-6s %-25s %s\n" "NAME" "TYPE" "ENABLED" "PORT" "HOSTNAME" "PATH"
  printf "%-20s %-10s %-8s %-6s %-25s %s\n" "----" "----" "-------" "----" "--------" "----"

  # Get services and format as table
  yq -r ".services | to_entries[] $FILTER_EXPR | [.key, .value.type, .value.enabled, (.value.dev_port // \"-\"), (.value.hostname // \"-\"), .value.path] | @tsv" "$SERVICES_FILE" | \
  while IFS=$'\t' read -r name type enabled port hostname path; do
    # Convert enabled to checkmark
    if [ "$enabled" = "true" ]; then
      enabled_str="✓"
    else
      enabled_str="✗"
    fi
    printf "%-20s %-10s %-8s %-6s %-25s %s\n" "$name" "$type" "$enabled_str" "$port" "$hostname" "$path"
  done

  echo ""

  # Summary
  total=$(yq -r '.services | length' "$SERVICES_FILE")
  enabled_count=$(yq -r '.services | to_entries | map(select(.value.enabled == true)) | length' "$SERVICES_FILE")
  disabled_count=$((total - enabled_count))

  echo "Total: $total services ($enabled_count enabled, $disabled_count disabled)"
fi
