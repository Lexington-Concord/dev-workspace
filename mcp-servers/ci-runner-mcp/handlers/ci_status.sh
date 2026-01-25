#!/usr/bin/env bash
# Handler: ci_status - Quick summary of last CI results from cache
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

# Detect template type
template_type=$(detect_template_type "$service_path")

echo "=== CI Status Summary ==="
echo "Service: $service_path ($template_type)"
echo ""

SERVICE_CACHE_DIR="${CACHE_DIR}/${service_path}"

# Test results
echo "--- Tests ---"
if [[ -f "${SERVICE_CACHE_DIR}/last-test-run.json" ]]; then
    TEST_DATA=$(cat "${SERVICE_CACHE_DIR}/last-test-run.json")
    passed=$(echo "$TEST_DATA" | jq -r '.passed // 0')
    failed=$(echo "$TEST_DATA" | jq -r '.failed // 0')
    coverage=$(echo "$TEST_DATA" | jq -r '.coverage // "N/A"')
    timestamp=$(echo "$TEST_DATA" | jq -r '.timestamp // "unknown"')

    if [[ "$failed" -gt 0 ]]; then
        echo "Status: FAILED"
    else
        echo "Status: PASSED"
    fi
    echo "Results: $passed passed, $failed failed"
    echo "Coverage: ${coverage}%"
    echo "Last run: $timestamp"
else
    echo "No cached test results"
fi

echo ""

# Lint results
echo "--- Linting ---"
if [[ -f "${SERVICE_CACHE_DIR}/last-lint-run.json" ]]; then
    LINT_DATA=$(cat "${SERVICE_CACHE_DIR}/last-lint-run.json")
    violations=$(echo "$LINT_DATA" | jq -r '.violations // 0')
    exit_code=$(echo "$LINT_DATA" | jq -r '.exit_code // 0')
    timestamp=$(echo "$LINT_DATA" | jq -r '.timestamp // "unknown"')

    if [[ "$exit_code" -eq 0 ]]; then
        echo "Status: PASSED"
    else
        echo "Status: FAILED"
    fi
    echo "Violations: $violations"
    echo "Last run: $timestamp"
else
    echo "No cached lint results"
fi

echo ""

# Type check results
echo "--- Type Checking ---"
if [[ -f "${SERVICE_CACHE_DIR}/last-typecheck-run.json" ]]; then
    TYPE_DATA=$(cat "${SERVICE_CACHE_DIR}/last-typecheck-run.json")
    errors=$(echo "$TYPE_DATA" | jq -r '.errors // 0')
    exit_code=$(echo "$TYPE_DATA" | jq -r '.exit_code // 0')
    timestamp=$(echo "$TYPE_DATA" | jq -r '.timestamp // "unknown"')

    if [[ "$exit_code" -eq 0 ]]; then
        echo "Status: PASSED"
    else
        echo "Status: FAILED"
    fi
    echo "Type errors: $errors"
    echo "Last run: $timestamp"
else
    echo "No cached type check results"
fi

echo ""
echo "=== Overall ==="

# Determine overall status
overall_status="UNKNOWN"
has_any_cache=false

for cache_file in "${SERVICE_CACHE_DIR}"/*.json; do
    if [[ -f "$cache_file" ]]; then
        has_any_cache=true
        exit_code=$(jq -r '.exit_code // 0' "$cache_file" 2>/dev/null || echo "0")
        if [[ "$exit_code" -ne 0 ]]; then
            overall_status="FAILING"
            break
        fi
        overall_status="PASSING"
    fi
done

if [[ "$has_any_cache" == "false" ]]; then
    echo "No cached results. Run tests, lint, or typecheck first."
else
    echo "Status: $overall_status"
fi
