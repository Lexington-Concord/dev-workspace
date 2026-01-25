#!/usr/bin/env bash
# Handler: run_tests - Execute tests (pytest for Python, Vitest for TypeScript)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"
source "$SCRIPT_DIR/lib/parsers.sh"

CACHE_DIR="${CACHE_DIR:-$SCRIPT_DIR/.cache}"
ARGS="$1"

# Parse arguments
service_path=$(echo "$ARGS" | jq -r '.service_path')
test_path=$(echo "$ARGS" | jq -r '.test_path // ""')
parallel=$(echo "$ARGS" | jq -r '.parallel // true')
coverage=$(echo "$ARGS" | jq -r '.coverage // true')

# Validate inputs
validate_service_path "$service_path" || exit 1
validate_test_path "$test_path" || exit 1

# Get absolute path and detect template type
abs_path=$(get_service_abs_path "$service_path")
template_type=$(detect_template_type "$service_path")

if [[ "$template_type" == "unknown" ]]; then
    echo "Error: Cannot detect template type for '$service_path'"
    echo "Expected pyproject.toml (Python) or package.json (TypeScript)"
    exit 1
fi

echo "=== Running Tests ==="
echo "Service: $service_path ($template_type)"
echo ""

cd "$abs_path"
TEST_EXIT=0

if [[ "$template_type" == "python" ]]; then
    # Python: pytest
    PYTEST_CMD="uv run pytest"

    # Add parallel execution
    if [[ "$parallel" == "true" ]]; then
        PYTEST_CMD="$PYTEST_CMD -n auto"
    fi

    # Add coverage
    if [[ "$coverage" == "true" ]]; then
        # Get the Python package name (usually the directory with __init__.py or the main source)
        # For fastapi-template it's "fastapi_template"
        pkg_name=$(basename "$abs_path" | tr '-' '_')
        PYTEST_CMD="$PYTEST_CMD --cov=${pkg_name} --cov-report=term-missing --cov-report=json"
    fi

    # Add test path if specified
    if [[ -n "$test_path" ]]; then
        PYTEST_CMD="$PYTEST_CMD $test_path"
    fi

    PYTEST_CMD="$PYTEST_CMD --tb=short -v"

    echo "Command: $PYTEST_CMD"
    echo ""

    OUTPUT=$(eval "$PYTEST_CMD" 2>&1) || TEST_EXIT=$?
    echo "$OUTPUT"

    # Parse results
    read -r passed failed <<< "$(extract_pytest_results "$OUTPUT")"
    cov=$(extract_pytest_coverage "$OUTPUT")

    # Cache results
    cache_test_run "$service_path" "$passed" "$failed" "$cov" "$template_type"

    echo ""
    echo "=== Summary ==="
    echo "Passed: $passed, Failed: $failed, Coverage: ${cov}%"

elif [[ "$template_type" == "typescript" ]]; then
    # TypeScript: vitest
    if [[ "$coverage" == "true" ]]; then
        TEST_CMD="npm run test:coverage"
    else
        TEST_CMD="npm test -- --run"  # --run for non-watch mode
    fi

    # Add test path if specified
    if [[ -n "$test_path" ]]; then
        TEST_CMD="$TEST_CMD -- $test_path"
    fi

    echo "Command: $TEST_CMD"
    echo ""

    OUTPUT=$(eval "$TEST_CMD" 2>&1) || TEST_EXIT=$?
    echo "$OUTPUT"

    # Parse results
    read -r passed failed <<< "$(extract_vitest_results "$OUTPUT")"

    # Get coverage from output if available
    cov="N/A"
    if [[ "$coverage" == "true" ]]; then
        # Try to extract from output line like "All files | 85.71 |"
        cov=$(echo "$OUTPUT" | grep -oP 'All files\s*\|\s*\K[\d.]+' | head -1 || echo "N/A")
    fi

    # Cache results
    cache_test_run "$service_path" "$passed" "$failed" "$cov" "$template_type"

    echo ""
    echo "=== Summary ==="
    echo "Passed: $passed, Failed: $failed, Coverage: ${cov}%"
fi

exit $TEST_EXIT
