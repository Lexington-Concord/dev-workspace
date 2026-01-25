#!/usr/bin/env bash
# Dependency Graph CLI - Wrapper for MCP tools
# Usage: dependency-graph.sh <tool> [service] [options]
#
# Examples:
#   dependency-graph.sh analyze_dependencies
#   dependency-graph.sh get_upstream fastapi-template
#   dependency-graph.sh get_downstream fastapi-template
#   dependency-graph.sh check_api_contract fastapi-template react-template
#   dependency-graph.sh find_affected fastapi-template
#   dependency-graph.sh validate_change fastapi-template '{"change": "remove /users endpoint"}'

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

usage() {
    cat <<EOF
Dependency Graph CLI

Usage: dependency-graph.sh <tool> [service] [options]

Tools:
  analyze_dependencies           Analyze all services and build dependency graph
  get_upstream <service>         Get services that <service> depends on
  get_downstream <service>       Get services that depend on <service>
  check_api_contract <a> <b>     Check API contract between services
  find_affected <service>        Find services affected by changes to <service>
  validate_change <service> <json> Validate if a change is safe

Options:
  --force                        Force re-analysis (ignore cache)
  --json                         Output in JSON format

Services:
  fastapi-template               Python backend service
  react-template                 TypeScript frontend service
  postgres                       PostgreSQL database

Examples:
  dependency-graph.sh analyze_dependencies
  dependency-graph.sh get_upstream react-template
  dependency-graph.sh check_api_contract fastapi-template react-template
  dependency-graph.sh find_affected fastapi-template
EOF
    exit 1
}

[[ $# -lt 1 ]] && usage

TOOL="$1"
shift

# Parse options
FORCE=false
JSON_OUTPUT=false
SERVICE=""
SERVICE_B=""
CHANGE_JSON=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --force) FORCE=true ;;
        --json) JSON_OUTPUT=true ;;
        -*)
            echo "Unknown option: $1"
            usage
            ;;
        *)
            # Positional arguments
            if [[ -z "$SERVICE" ]]; then
                SERVICE="$1"
            elif [[ -z "$SERVICE_B" ]]; then
                SERVICE_B="$1"
            elif [[ -z "$CHANGE_JSON" ]]; then
                CHANGE_JSON="$1"
            fi
            ;;
    esac
    shift
done

# Build JSON arguments based on tool
case "$TOOL" in
    analyze_dependencies)
        ARGS=$(jq -n \
            --argjson force "$FORCE" \
            --argjson json "$JSON_OUTPUT" \
            '{force: $force, json_output: $json}')
        ;;
    get_upstream|get_downstream|find_affected)
        if [[ -z "$SERVICE" ]]; then
            echo "Error: $TOOL requires a service argument"
            usage
        fi
        ARGS=$(jq -n \
            --arg service "$SERVICE" \
            --argjson json "$JSON_OUTPUT" \
            '{service: $service, json_output: $json}')
        ;;
    check_api_contract)
        if [[ -z "$SERVICE" || -z "$SERVICE_B" ]]; then
            echo "Error: check_api_contract requires two service arguments"
            usage
        fi
        ARGS=$(jq -n \
            --arg service_a "$SERVICE" \
            --arg service_b "$SERVICE_B" \
            --argjson json "$JSON_OUTPUT" \
            '{service_a: $service_a, service_b: $service_b, json_output: $json}')
        ;;
    validate_change)
        # For validate_change, the second positional arg is the change description
        # (SERVICE_B is used since it's the second positional)
        if [[ -z "$SERVICE" || -z "$SERVICE_B" ]]; then
            echo "Error: validate_change requires service and change description arguments"
            usage
        fi
        ARGS=$(jq -n \
            --arg service "$SERVICE" \
            --arg change "$SERVICE_B" \
            --argjson json "$JSON_OUTPUT" \
            '{service: $service, change: $change, json_output: $json}')
        ;;
    *)
        echo "Unknown tool: $TOOL"
        usage
        ;;
esac

# Execute handler directly (skip MCP server overhead)
HANDLER="$SCRIPT_DIR/handlers/${TOOL}.sh"

if [[ ! -f "$HANDLER" ]]; then
    echo "Error: Handler not found: $HANDLER"
    exit 1
fi

export CACHE_DIR="$SCRIPT_DIR/.cache"
exec bash "$HANDLER" "$ARGS"
