#!/usr/bin/env bash
# Handler: validate_change - Validate if a proposed change is safe
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"
source "$SCRIPT_DIR/lib/cache.sh"
source "$SCRIPT_DIR/lib/graph-builder.sh"

ARGS="$1"

# Parse arguments
service=$(echo "$ARGS" | jq -r '.service')
change=$(echo "$ARGS" | jq -r '.change')
json_output=$(echo "$ARGS" | jq -r '.json_output // false')

# Validate service
if ! validate_service "$service"; then
    exit 1
fi

# Validate change description
if ! validate_change_description "$change"; then
    exit 1
fi

echo "=== Change Safety Validation ==="
echo ""
echo "Service: $service"
echo "Proposed change: $change"
echo ""

# Parse the change to understand what's being modified
# Common patterns:
# - "remove endpoint /xyz"
# - "change schema for /xyz"
# - "add field to /xyz"
# - "deprecate /xyz"

change_type="unknown"
affected_endpoint=""
risk_level="low"

change_lower=$(echo "$change" | tr '[:upper:]' '[:lower:]')

if [[ "$change_lower" =~ remove.*(/[a-z0-9/_-]+) ]]; then
    change_type="remove_endpoint"
    affected_endpoint="${BASH_REMATCH[1]}"
    risk_level="high"
elif [[ "$change_lower" =~ delete.*(/[a-z0-9/_-]+) ]]; then
    change_type="remove_endpoint"
    affected_endpoint="${BASH_REMATCH[1]}"
    risk_level="high"
elif [[ "$change_lower" =~ deprecate.*(/[a-z0-9/_-]+) ]]; then
    change_type="deprecate"
    affected_endpoint="${BASH_REMATCH[1]}"
    risk_level="medium"
elif [[ "$change_lower" =~ (change|modify).*schema.*(/[a-z0-9/_-]+) ]]; then
    change_type="schema_change"
    affected_endpoint="${BASH_REMATCH[2]}"
    risk_level="medium"
elif [[ "$change_lower" =~ (change|modify).*(/[a-z0-9/_-]+) ]]; then
    change_type="modify_endpoint"
    affected_endpoint="${BASH_REMATCH[2]}"
    risk_level="medium"
elif [[ "$change_lower" =~ add.*(field|endpoint|parameter) ]]; then
    change_type="additive"
    risk_level="low"
fi

# Get downstream dependencies
downstream_result=$(get_downstream "$service")
downstream_services=$(echo "$downstream_result" | jq -r '.downstream[].source // empty')

# Check if any downstream service uses the affected endpoint
affected_users=()
safe=true

if [[ -n "$affected_endpoint" && -n "$downstream_services" ]]; then
    while IFS= read -r consumer; do
        [[ -z "$consumer" ]] && continue

        # Get consumer's analysis
        analysis=$(get_service_analysis "$consumer" "analysis")
        service_type=$(echo "$analysis" | jq -r '.type // "unknown"')

        # Check if consumer uses the affected endpoint
        uses_endpoint=false
        if [[ "$service_type" == "typescript" ]]; then
            patterns=$(echo "$analysis" | jq -r '.fetch_calls.api_patterns[]? // empty')
            if echo "$patterns" | grep -q "$affected_endpoint"; then
                uses_endpoint=true
            fi
        elif [[ "$service_type" == "python" ]]; then
            patterns=$(echo "$analysis" | jq -r '.http_calls.calls[]?.url_pattern // empty')
            if echo "$patterns" | grep -q "$affected_endpoint"; then
                uses_endpoint=true
            fi
        fi

        if [[ "$uses_endpoint" == "true" ]]; then
            affected_users+=("$consumer")
            safe=false
        fi
    done <<< "$downstream_services"
fi

# Build recommendations
recommendations=()

if [[ "$change_type" == "remove_endpoint" && "$safe" == "false" ]]; then
    recommendations+=("Mark endpoint as deprecated before removal")
    recommendations+=("Update affected services: ${affected_users[*]}")
    recommendations+=("Add migration guide for consumers")
    recommendations+=("Consider versioned API (e.g., /v2$affected_endpoint)")
elif [[ "$change_type" == "schema_change" ]]; then
    recommendations+=("Ensure schema changes are backward-compatible")
    recommendations+=("Add default values for new required fields")
    recommendations+=("Update client type definitions")
elif [[ "$change_type" == "deprecate" ]]; then
    recommendations+=("Add deprecation warning in API response headers")
    recommendations+=("Set deprecation timeline and communicate to consumers")
    recommendations+=("Document migration path")
fi

if [[ "$json_output" == "true" ]]; then
    affected_json="[]"
    recommendations_json="[]"

    if [[ ${#affected_users[@]} -gt 0 ]]; then
        affected_json=$(printf '%s\n' "${affected_users[@]}" | jq -R . | jq -s '.')
    fi
    if [[ ${#recommendations[@]} -gt 0 ]]; then
        recommendations_json=$(printf '%s\n' "${recommendations[@]}" | jq -R . | jq -s '.')
    fi

    jq -n \
        --arg service "$service" \
        --arg change "$change" \
        --arg change_type "$change_type" \
        --arg affected_endpoint "$affected_endpoint" \
        --argjson safe "$safe" \
        --arg risk_level "$risk_level" \
        --argjson affected_services "$affected_json" \
        --argjson recommendations "$recommendations_json" \
        '{
            service: $service,
            change: $change,
            change_type: $change_type,
            affected_endpoint: $affected_endpoint,
            safe: $safe,
            risk_level: $risk_level,
            affected_services: $affected_services,
            recommendations: $recommendations
        }'
else
    echo "Change analysis:"
    echo "  Type: $change_type"
    if [[ -n "$affected_endpoint" ]]; then
        echo "  Affected endpoint: $affected_endpoint"
    fi
    echo "  Risk level: $risk_level"
    echo ""

    if [[ "$safe" == "true" ]]; then
        echo "✅ Change appears SAFE"
        echo ""
        if [[ ${#downstream_services[@]} -eq 0 ]]; then
            echo "No downstream dependencies detected."
        else
            echo "No downstream services use the affected endpoint."
        fi
    else
        echo "❌ Change is UNSAFE"
        echo ""
        echo "Affected services:"
        for user in "${affected_users[@]}"; do
            echo "  - $user"
        done
    fi

    if [[ ${#recommendations[@]} -gt 0 ]]; then
        echo ""
        echo "Recommendations:"
        for rec in "${recommendations[@]}"; do
            echo "  • $rec"
        done
    fi
fi

exit 0
