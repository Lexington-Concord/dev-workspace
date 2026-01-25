#!/usr/bin/env bash
# Handler: run_typecheck - Execute type checker (mypy for Python, tsc for TypeScript)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"
source "$SCRIPT_DIR/lib/parsers.sh"

CACHE_DIR="${CACHE_DIR:-$SCRIPT_DIR/.cache}"
ARGS="$1"

# Parse arguments
service_path=$(echo "$ARGS" | jq -r '.service_path')

# Validate inputs
validate_service_path "$service_path" || exit 1

# Get absolute path and detect template type
abs_path=$(get_service_abs_path "$service_path")
template_type=$(detect_template_type "$service_path")

if [[ "$template_type" == "unknown" ]]; then
    echo "Error: Cannot detect template type for '$service_path'"
    exit 1
fi

echo "=== Running Type Checker ==="
echo "Service: $service_path ($template_type)"

if [[ "$template_type" == "python" ]]; then
    echo ""
    echo "WARNING: Python mypy is NOT parallel-safe due to type caches."
    echo "Do not run multiple mypy instances simultaneously."
fi

echo ""

cd "$abs_path"
TYPE_EXIT=0
errors=0

if [[ "$template_type" == "python" ]]; then
    # Python: mypy
    pkg_name=$(basename "$abs_path" | tr '-' '_')
    OUTPUT=$(uv run mypy "$pkg_name" 2>&1) || TYPE_EXIT=$?

    echo "$OUTPUT"
    errors=$(extract_mypy_errors "$OUTPUT")

    # Cache results
    cache_typecheck_run "$service_path" "$errors" "$TYPE_EXIT" "$template_type"

elif [[ "$template_type" == "typescript" ]]; then
    # TypeScript: tsc
    OUTPUT=$(npm run typecheck 2>&1) || TYPE_EXIT=$?

    echo "$OUTPUT"
    errors=$(extract_tsc_errors "$OUTPUT")

    # Cache results
    cache_typecheck_run "$service_path" "$errors" "$TYPE_EXIT" "$template_type"
fi

echo ""
echo "=== Summary ==="
echo "Type errors: $errors"
echo "Exit code: $TYPE_EXIT"

exit $TYPE_EXIT
