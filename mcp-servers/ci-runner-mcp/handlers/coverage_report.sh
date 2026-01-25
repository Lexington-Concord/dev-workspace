#!/usr/bin/env bash
# Handler: coverage_report - Display coverage analysis with gap identification
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"
source "$SCRIPT_DIR/lib/parsers.sh"

CACHE_DIR="${CACHE_DIR:-$SCRIPT_DIR/.cache}"
ARGS="$1"

# Parse arguments
service_path=$(echo "$ARGS" | jq -r '.service_path')
show_missing=$(echo "$ARGS" | jq -r '.show_missing // true')

# Validate inputs
validate_service_path "$service_path" || exit 1

# Get absolute path and detect template type
abs_path=$(get_service_abs_path "$service_path")
template_type=$(detect_template_type "$service_path")

if [[ "$template_type" == "unknown" ]]; then
    echo "Error: Cannot detect template type for '$service_path'"
    exit 1
fi

echo "=== Coverage Report ==="
echo "Service: $service_path ($template_type)"
echo ""

cd "$abs_path"

if [[ "$template_type" == "python" ]]; then
    # Python: coverage.json from pytest-cov
    COVERAGE_FILE="coverage.json"
    THRESHOLD=90

    if [[ ! -f "$COVERAGE_FILE" ]]; then
        echo "No coverage data found."
        echo "Run tests with coverage first: run_tests with coverage=true"
        exit 1
    fi

    # Get total coverage
    total_coverage=$(jq -r '.totals.percent_covered | floor' "$COVERAGE_FILE" 2>/dev/null || echo "N/A")
    echo "Total Coverage: ${total_coverage}%"
    echo "Threshold: ${THRESHOLD}%"
    echo ""

    if [[ "$total_coverage" != "N/A" && "$total_coverage" -lt "$THRESHOLD" ]]; then
        echo "WARNING: Coverage is below threshold!"
    fi

    if [[ "$show_missing" == "true" ]]; then
        echo "--- Files Below ${THRESHOLD}% Coverage ---"
        gaps=$(parse_coverage_gaps "$COVERAGE_FILE" "$THRESHOLD")
        if [[ -n "$gaps" ]]; then
            echo "$gaps"
        else
            echo "All files meet coverage threshold!"
        fi
    fi

elif [[ "$template_type" == "typescript" ]]; then
    # TypeScript: coverage-summary.json from vitest
    COVERAGE_FILE="coverage/coverage-summary.json"
    THRESHOLD=80

    if [[ ! -f "$COVERAGE_FILE" ]]; then
        echo "No coverage data found."
        echo "Run tests with coverage first: npm run test:coverage"
        exit 1
    fi

    # Get total coverage
    total_coverage=$(jq -r '.total.lines.pct | floor' "$COVERAGE_FILE" 2>/dev/null || echo "N/A")
    echo "Total Coverage: ${total_coverage}%"
    echo "Threshold: ${THRESHOLD}%"
    echo ""

    if [[ "$total_coverage" != "N/A" && "$total_coverage" -lt "$THRESHOLD" ]]; then
        echo "WARNING: Coverage is below threshold!"
    fi

    if [[ "$show_missing" == "true" ]]; then
        echo "--- Files Below ${THRESHOLD}% Coverage ---"
        gaps=$(parse_vitest_coverage_gaps "$COVERAGE_FILE" "$THRESHOLD")
        if [[ -n "$gaps" ]]; then
            echo "$gaps"
        else
            echo "All files meet coverage threshold!"
        fi
    fi
fi

echo ""
echo "=== Coverage Details ==="
echo "Use show_missing=false to hide per-file details"
