#!/usr/bin/env bash
# CI Runner CLI - Wrapper for MCP tools
# Usage: ci-runner.sh <tool> <service_path> [options]
#
# Examples:
#   ci-runner.sh run_tests fastapi-template
#   ci-runner.sh run_lint fastapi-template --fix
#   ci-runner.sh run_typecheck react-template
#   ci-runner.sh ci_status fastapi-template

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

usage() {
    cat <<EOF
CI Runner CLI

Usage: ci-runner.sh <tool> <service_path> [options]

Tools:
  run_tests      Run tests (pytest/vitest) with coverage
  run_lint       Run linter (ruff/biome)
  run_typecheck  Run type checker (mypy/tsc)
  ci_status      Quick summary from cache
  coverage       Coverage gap analysis

Options:
  --no-fix       Skip auto-fix (run_lint only, fix is default)
  --no-parallel  Disable parallel execution (run_tests only)
  --no-coverage  Skip coverage report (run_tests only)

Examples:
  ci-runner.sh run_tests fastapi-template
  ci-runner.sh run_lint react-template         # auto-fixes by default
  ci-runner.sh run_lint fastapi-template --no-fix  # check only
  ci-runner.sh ci_status fastapi-template
EOF
    exit 1
}

[[ $# -lt 2 ]] && usage

TOOL="$1"
SERVICE_PATH="$2"
shift 2

# Parse options
FIX=true
PARALLEL=true
COVERAGE=true

while [[ $# -gt 0 ]]; do
    case "$1" in
        --no-fix) FIX=false ;;
        --no-parallel) PARALLEL=false ;;
        --no-coverage) COVERAGE=false ;;
        *) echo "Unknown option: $1"; usage ;;
    esac
    shift
done

# Build JSON arguments
case "$TOOL" in
    run_tests)
        ARGS=$(jq -n \
            --arg sp "$SERVICE_PATH" \
            --argjson parallel "$PARALLEL" \
            --argjson coverage "$COVERAGE" \
            '{service_path: $sp, parallel: $parallel, coverage: $coverage}')
        ;;
    run_lint)
        ARGS=$(jq -n \
            --arg sp "$SERVICE_PATH" \
            --argjson fix "$FIX" \
            '{service_path: $sp, fix: $fix}')
        ;;
    run_typecheck|ci_status|coverage_report)
        ARGS=$(jq -n --arg sp "$SERVICE_PATH" '{service_path: $sp}')
        ;;
    coverage)
        TOOL="coverage_report"
        ARGS=$(jq -n --arg sp "$SERVICE_PATH" '{service_path: $sp}')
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
