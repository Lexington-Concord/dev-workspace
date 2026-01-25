#!/usr/bin/env bash
# Handler: find_affected - Find services affected by changes to a service
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$SCRIPT_DIR/lib/security.sh"
source "$SCRIPT_DIR/lib/graph-builder.sh"

ARGS="$1"

# Parse arguments
service=$(echo "$ARGS" | jq -r '.service')
json_output=$(echo "$ARGS" | jq -r '.json_output // false')

# Validate service
if ! validate_service "$service"; then
    exit 1
fi

echo "=== Impact Analysis for $service ==="
echo ""

# Get downstream dependencies
downstream_result=$(get_downstream "$service")
downstream=$(echo "$downstream_result" | jq -c '.downstream[]?')

if [[ -z "$downstream" ]]; then
    if [[ "$json_output" == "true" ]]; then
        jq -n \
            --arg service "$service" \
            '{
                service: $service,
                affected_services: [],
                impact_level: "none",
                message: "No downstream dependencies found"
            }'
    else
        echo "No downstream dependencies found for $service."
        echo "Changes to this service will not directly affect other services."
    fi
    exit 0
fi

# Build impact report
affected=()
impact_details=()

while IFS= read -r dep; do
    [[ -z "$dep" ]] && continue

    dep_source=$(echo "$dep" | jq -r '.source')
    dep_type=$(echo "$dep" | jq -r '.type')

    affected+=("$dep_source")

    # Get analysis for affected service to understand scope
    analysis=$(get_service_analysis "$dep_source" "analysis")

    endpoint_count=0
    service_type=$(echo "$analysis" | jq -r '.type // "unknown"')

    if [[ "$service_type" == "typescript" ]]; then
        endpoint_count=$(echo "$analysis" | jq -r '.fetch_calls.api_patterns | length // 0')
    elif [[ "$service_type" == "python" ]]; then
        endpoint_count=$(echo "$analysis" | jq -r '.http_calls.calls | length // 0')
    fi

    # Determine impact level
    level="low"
    if [[ $endpoint_count -gt 10 ]]; then
        level="high"
    elif [[ $endpoint_count -gt 5 ]]; then
        level="medium"
    fi

    impact_details+=("{\"service\": \"$dep_source\", \"dependency_type\": \"$dep_type\", \"endpoints_used\": $endpoint_count, \"impact_level\": \"$level\"}")
done <<< "$downstream"

# Determine overall impact level
overall_level="low"
high_count=0
for detail in "${impact_details[@]}"; do
    level=$(echo "$detail" | jq -r '.impact_level')
    if [[ "$level" == "high" ]]; then
        ((high_count++)) || true
    fi
done
if [[ $high_count -gt 0 ]]; then
    overall_level="high"
elif [[ ${#affected[@]} -gt 2 ]]; then
    overall_level="medium"
fi

if [[ "$json_output" == "true" ]]; then
    affected_json=$(printf '%s\n' "${affected[@]}" | jq -R . | jq -s '.')
    details_json=$(printf '%s\n' "${impact_details[@]}" | jq -s '.')

    jq -n \
        --arg service "$service" \
        --argjson affected "$affected_json" \
        --argjson details "$details_json" \
        --arg level "$overall_level" \
        '{
            service: $service,
            affected_services: $affected,
            impact_level: $level,
            details: $details
        }'
else
    echo "Services affected by changes to $service:"
    echo ""

    for detail in "${impact_details[@]}"; do
        svc=$(echo "$detail" | jq -r '.service')
        level=$(echo "$detail" | jq -r '.impact_level')
        endpoints=$(echo "$detail" | jq -r '.endpoints_used')

        case "$level" in
            high)   icon="🔴" ;;
            medium) icon="🟡" ;;
            *)      icon="🟢" ;;
        esac

        echo "  $icon $svc (impact: $level, uses ~$endpoints endpoints)"
    done

    echo ""
    echo "Overall impact level: $overall_level"

    if [[ "$overall_level" == "high" ]]; then
        echo ""
        echo "⚠️  Recommendations:"
        echo "  - Coordinate changes with affected service owners"
        echo "  - Consider backward-compatible API changes"
        echo "  - Update affected services before deploying"
    fi
fi

exit 0
