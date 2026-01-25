#!/usr/bin/env bash
# Handler: run_lint - Execute linter (ruff for Python, Biome for TypeScript)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"
source "$SCRIPT_DIR/lib/parsers.sh"

CACHE_DIR="${CACHE_DIR:-$SCRIPT_DIR/.cache}"
ARGS="$1"

# Parse arguments
service_path=$(echo "$ARGS" | jq -r '.service_path')
fix=$(echo "$ARGS" | jq -r '.fix // false')

# Validate inputs
validate_service_path "$service_path" || exit 1

# Get absolute path and detect template type
abs_path=$(get_service_abs_path "$service_path")
template_type=$(detect_template_type "$service_path")

if [[ "$template_type" == "unknown" ]]; then
    echo "Error: Cannot detect template type for '$service_path'"
    exit 1
fi

echo "=== Running Linter ==="
echo "Service: $service_path ($template_type)"
echo "Auto-fix: $fix"
echo ""

cd "$abs_path"
LINT_EXIT=0
violations=0

if [[ "$template_type" == "python" ]]; then
    # Python: ruff
    echo "--- Ruff Check ---"

    if [[ "$fix" == "true" ]]; then
        # Get the main source directory
        pkg_name=$(basename "$abs_path" | tr '-' '_')
        OUTPUT=$(uv run ruff check --fix "$pkg_name" 2>&1) || LINT_EXIT=$?
    else
        pkg_name=$(basename "$abs_path" | tr '-' '_')
        OUTPUT=$(uv run ruff check "$pkg_name" 2>&1) || LINT_EXIT=$?
    fi

    echo "$OUTPUT"
    violations=$(extract_ruff_violations "$OUTPUT")

    echo ""
    echo "--- Ruff Format ---"

    if [[ "$fix" == "true" ]]; then
        # Actually format files
        FORMAT_OUTPUT=$(uv run ruff format "$pkg_name" 2>&1) || FORMAT_EXIT=$?
        echo "$FORMAT_OUTPUT"
    else
        # Check-only mode
        FORMAT_OUTPUT=$(uv run ruff format --check "$pkg_name" 2>&1) || FORMAT_EXIT=$?
        echo "$FORMAT_OUTPUT"

        if [[ "${FORMAT_EXIT:-0}" -ne 0 ]]; then
            LINT_EXIT=1
            echo ""
            echo "Tip: Run without --no-fix to auto-format"
        fi
    fi

    # Cache results
    cache_lint_run "$service_path" "$violations" "$LINT_EXIT" "$template_type"

elif [[ "$template_type" == "typescript" ]]; then
    # TypeScript: Biome
    echo "--- Biome Check ---"

    if [[ "$fix" == "true" ]]; then
        OUTPUT=$(npm run lint:fix 2>&1) || LINT_EXIT=$?
    else
        OUTPUT=$(npm run lint 2>&1) || LINT_EXIT=$?
    fi

    echo "$OUTPUT"
    violations=$(extract_biome_violations "$OUTPUT")

    # Cache results
    cache_lint_run "$service_path" "$violations" "$LINT_EXIT" "$template_type"
fi

echo ""
echo "=== Summary ==="
echo "Violations: $violations"
echo "Exit code: $LINT_EXIT"

exit $LINT_EXIT
