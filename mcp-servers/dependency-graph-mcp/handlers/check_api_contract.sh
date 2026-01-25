#!/usr/bin/env bash
# Handler: check_api_contract - Compare API contracts between services
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"
source "$SCRIPT_DIR/lib/cache.sh"

ARGS="$1"

# Parse arguments
service_a=$(echo "$ARGS" | jq -r '.service_a')  # Provider (e.g., fastapi-template)
service_b=$(echo "$ARGS" | jq -r '.service_b')  # Consumer (e.g., react-template)
json_output=$(echo "$ARGS" | jq -r '.json_output // false')

# Validate services
if ! validate_service "$service_a"; then
    exit 1
fi
if ! validate_service "$service_b"; then
    exit 1
fi

WORKSPACE_ROOT="/home/matthew/workspace/meta-work"
OPENAPI_SPEC="${WORKSPACE_ROOT}/specs/openapi.json"

echo "=== API Contract Check ==="
echo ""
echo "Provider: $service_a"
echo "Consumer: $service_b"
echo ""

# Check if OpenAPI spec exists
if [[ ! -f "$OPENAPI_SPEC" ]]; then
    echo "Error: OpenAPI spec not found at $OPENAPI_SPEC"
    echo "Run the backend server and fetch /openapi.json to generate it."
    exit 1
fi

# Get available endpoints from OpenAPI spec
available_endpoints=$(jq -r '.paths | keys[]' "$OPENAPI_SPEC" 2>/dev/null)

# Get consumed endpoints from consumer's analysis
consumer_analysis=$(get_service_analysis "$service_b" "analysis")

if [[ "$consumer_analysis" == "{}" ]]; then
    echo "Warning: No analysis found for $service_b"
    echo "Run analyze_dependencies first."
    exit 1
fi

# Extract consumed endpoints based on service type
service_type=$(echo "$consumer_analysis" | jq -r '.type')
consumed_endpoints=""

if [[ "$service_type" == "typescript" ]]; then
    consumed_endpoints=$(echo "$consumer_analysis" | jq -r '.fetch_calls.api_patterns[]? // empty')
elif [[ "$service_type" == "python" ]]; then
    # For Python, extract from HTTP calls
    consumed_endpoints=$(echo "$consumer_analysis" | jq -r '.http_calls.calls[]?.url_pattern // empty' | grep -oP '/[a-zA-Z0-9_/-]+' || true)
fi

# Check compatibility
compatible=true
issues=()
present=()
missing=()

while IFS= read -r endpoint; do
    [[ -z "$endpoint" ]] && continue

    # Check if endpoint exists in spec (simple prefix match for base paths)
    found=false

    # Extract base path (e.g., /users from /users/{user_id})
    base_path=$(echo "$endpoint" | grep -oP '^/[a-zA-Z0-9_-]+' || echo "$endpoint")

    while IFS= read -r available; do
        [[ -z "$available" ]] && continue

        # Extract base from available endpoint
        available_base=$(echo "$available" | grep -oP '^/[a-zA-Z0-9_-]+' || echo "$available")

        # Match if base paths are the same or exact match
        if [[ "$base_path" == "$available_base" ]] || [[ "$endpoint" == "$available" ]]; then
            found=true
            present+=("$endpoint")
            break
        fi
    done <<< "$available_endpoints"

    if [[ "$found" == "false" ]]; then
        compatible=false
        missing+=("$endpoint")
        issues+=("Endpoint $endpoint not found in $service_a API")
    fi
done <<< "$consumed_endpoints"

# Build result
if [[ "$json_output" == "true" ]]; then
    present_json="[]"
    missing_json="[]"
    issues_json="[]"

    if [[ ${#present[@]} -gt 0 ]]; then
        present_json=$(printf '%s\n' "${present[@]}" | jq -R . | jq -s '.')
    fi
    if [[ ${#missing[@]} -gt 0 ]]; then
        missing_json=$(printf '%s\n' "${missing[@]}" | jq -R . | jq -s '.')
    fi
    if [[ ${#issues[@]} -gt 0 ]]; then
        issues_json=$(printf '%s\n' "${issues[@]}" | jq -R . | jq -s '.')
    fi

    jq -n \
        --arg provider "$service_a" \
        --arg consumer "$service_b" \
        --argjson compatible "$compatible" \
        --argjson present "$present_json" \
        --argjson missing "$missing_json" \
        --argjson issues "$issues_json" \
        '{
            provider: $provider,
            consumer: $consumer,
            compatible: $compatible,
            consumed_endpoints: {present: $present, missing: $missing},
            issues: $issues
        }'
else
    echo "Available endpoints in $service_a:"
    echo "$available_endpoints" | sed 's/^/  /'
    echo ""

    echo "Consumed endpoints by $service_b:"
    if [[ -z "$consumed_endpoints" ]]; then
        echo "  (none detected)"
    else
        echo "$consumed_endpoints" | sed 's/^/  /'
    fi
    echo ""

    if [[ "$compatible" == "true" ]]; then
        echo "✅ Contract compatible - all consumed endpoints are available"
    else
        echo "❌ Contract INCOMPATIBLE"
        echo ""
        echo "Issues:"
        for issue in "${issues[@]}"; do
            echo "  - $issue"
        done
    fi
fi

exit 0
