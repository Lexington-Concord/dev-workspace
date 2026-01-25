#!/usr/bin/env bash
# Handler: analyze_dependencies - Build or refresh the dependency graph
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/graph-builder.sh"

ARGS="$1"

# Parse arguments
force=$(echo "$ARGS" | jq -r '.force // false')
json_output=$(echo "$ARGS" | jq -r '.json_output // false')

echo "=== Analyzing Service Dependencies ==="
echo ""

# Build the graph
graph=$(build_dependency_graph "$force")

if [[ "$json_output" == "true" ]]; then
    echo "$graph" | jq .
else
    print_graph_summary "$graph"
fi

exit 0
