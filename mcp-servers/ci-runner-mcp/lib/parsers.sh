#!/usr/bin/env bash
# Output parsers and caching utilities for CI Runner MCP

# Cache directory (set by server.sh)
CACHE_DIR="${CACHE_DIR:-$(dirname "${BASH_SOURCE[0]}")/../.cache}"

# Extract coverage percentage from pytest output
# Input: pytest output text
# Output: coverage percentage (e.g., "92") or "N/A"
extract_pytest_coverage() {
    local output="$1"
    # Look for TOTAL line: "TOTAL    1234    123    90%"
    echo "$output" | grep -oP 'TOTAL\s+\d+\s+\d+\s+\K\d+(?=%)' | tail -1 || echo "N/A"
}

# Extract pass/fail counts from pytest output
# Input: pytest output text
# Output: "passed failed" (e.g., "10 2")
extract_pytest_results() {
    local output="$1"
    local passed failed

    # Look for "X passed" pattern
    passed=$(echo "$output" | grep -oP '\d+(?= passed)' | tail -1 || echo "0")
    # Look for "X failed" pattern
    failed=$(echo "$output" | grep -oP '\d+(?= failed)' | tail -1 || echo "0")

    echo "${passed:-0} ${failed:-0}"
}

# Extract vitest results from output
# Input: vitest output text
# Output: "passed failed" (e.g., "10 2")
extract_vitest_results() {
    local output="$1"
    local passed failed

    # Vitest output: "Tests  X passed | Y failed"
    passed=$(echo "$output" | grep -oP '\d+(?= passed)' | tail -1 || echo "0")
    failed=$(echo "$output" | grep -oP '\d+(?= failed)' | tail -1 || echo "0")

    echo "${passed:-0} ${failed:-0}"
}

# Extract ruff violation count
# Input: ruff check output
# Output: violation count (e.g., "5")
extract_ruff_violations() {
    local output="$1"
    local count
    # Count lines that look like violations (file.py:line:col: RULE message)
    # Note: grep -c returns 0 AND exit code 1 when no matches, so capture first
    count=$(echo "$output" | grep -cP '^\S+\.py:\d+:\d+:' 2>/dev/null) || true
    echo "${count:-0}"
}

# Extract mypy error count
# Input: mypy output
# Output: error count (e.g., "3")
extract_mypy_errors() {
    local output="$1"
    # Look for "Found X error" pattern
    echo "$output" | grep -oP '(?<=Found )\d+(?= error)' | tail -1 || echo "0"
}

# Extract biome violation count
# Input: biome check output
# Output: violation count
extract_biome_violations() {
    local output="$1"
    local count
    # Count diagnostic lines (usually starts with file path)
    count=$(echo "$output" | grep -cP '^\s*[✖×]' 2>/dev/null) || true
    echo "${count:-0}"
}

# Extract tsc error count
# Input: tsc output
# Output: error count
extract_tsc_errors() {
    local output="$1"
    local count
    # Count error lines (file.ts(line,col): error TS...)
    count=$(echo "$output" | grep -cP '\(\d+,\d+\): error TS' 2>/dev/null) || true
    echo "${count:-0}"
}

# Cache test run results
cache_test_run() {
    local service_path="$1"
    local passed="$2"
    local failed="$3"
    local coverage="$4"
    local template_type="$5"

    local cache_dir="${CACHE_DIR}/${service_path}"
    mkdir -p "$cache_dir"

    cat > "${cache_dir}/last-test-run.json" <<EOF
{
  "passed": ${passed:-0},
  "failed": ${failed:-0},
  "coverage": "${coverage:-N/A}",
  "template_type": "${template_type}",
  "timestamp": "$(date -Iseconds)"
}
EOF
}

# Cache lint run results
cache_lint_run() {
    local service_path="$1"
    local violations="$2"
    local exit_code="$3"
    local template_type="$4"

    local cache_dir="${CACHE_DIR}/${service_path}"
    mkdir -p "$cache_dir"

    cat > "${cache_dir}/last-lint-run.json" <<EOF
{
  "violations": ${violations:-0},
  "exit_code": ${exit_code:-0},
  "template_type": "${template_type}",
  "timestamp": "$(date -Iseconds)"
}
EOF
}

# Cache typecheck run results
cache_typecheck_run() {
    local service_path="$1"
    local errors="$2"
    local exit_code="$3"
    local template_type="$4"

    local cache_dir="${CACHE_DIR}/${service_path}"
    mkdir -p "$cache_dir"

    cat > "${cache_dir}/last-typecheck-run.json" <<EOF
{
  "errors": ${errors:-0},
  "exit_code": ${exit_code:-0},
  "template_type": "${template_type}",
  "timestamp": "$(date -Iseconds)"
}
EOF
}

# Read cached result file
# Input: service_path, result_type (test-run, lint-run, typecheck-run)
# Output: JSON content or empty
read_cache() {
    local service_path="$1"
    local result_type="$2"

    local cache_file="${CACHE_DIR}/${service_path}/last-${result_type}.json"

    if [[ -f "$cache_file" ]]; then
        cat "$cache_file"
    else
        echo "{}"
    fi
}

# Parse coverage gaps from pytest coverage JSON
# Input: path to coverage.json
# Output: files below threshold with percentages
parse_coverage_gaps() {
    local coverage_file="$1"
    local threshold="${2:-90}"

    if [[ ! -f "$coverage_file" ]]; then
        echo "No coverage data found"
        return 1
    fi

    jq -r --argjson threshold "$threshold" \
        '.files | to_entries[] | select(.value.summary.percent_covered < $threshold) | "\(.key): \(.value.summary.percent_covered | floor)%"' \
        "$coverage_file" 2>/dev/null || echo "Failed to parse coverage data"
}

# Parse vitest coverage JSON
# Input: path to coverage-summary.json (vitest format)
# Output: files below threshold
parse_vitest_coverage_gaps() {
    local coverage_file="$1"
    local threshold="${2:-80}"

    if [[ ! -f "$coverage_file" ]]; then
        echo "No coverage data found"
        return 1
    fi

    jq -r --argjson threshold "$threshold" \
        'to_entries[] | select(.key != "total") | select(.value.lines.pct < $threshold) | "\(.key): \(.value.lines.pct | floor)%"' \
        "$coverage_file" 2>/dev/null || echo "Failed to parse coverage data"
}
