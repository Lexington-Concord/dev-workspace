#!/usr/bin/env bash
# Dependency graph builder
# Constructs the dependency graph from service analysis results

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/security.sh"
source "$SCRIPT_DIR/cache.sh"
source "$SCRIPT_DIR/python-analyzer.sh"
source "$SCRIPT_DIR/typescript-analyzer.sh"

# Build complete dependency graph
build_dependency_graph() {
    local force="${1:-false}"

    local services=()
    local dependencies=()

    # Analyze each service
    for service in $(list_services); do
        local service_path
        local service_type

        service_path=$(get_service_path "$service")
        service_type=$(get_service_type "$service")

        services+=("$service")

        # Skip non-analyzable services (database, mcp)
        if ! is_analyzable_service "$service"; then
            continue
        fi

        # Check if we need to re-analyze
        local analysis=""
        if [[ "$force" != "true" ]] && ! is_cache_stale "$service" "$service_path"; then
            # Use cached analysis
            analysis=$(get_service_analysis "$service" "analysis")
        fi

        if [[ -z "$analysis" || "$analysis" == "{}" ]]; then
            # Perform analysis based on service type
            case "$service_type" in
                python)
                    analysis=$(analyze_python_service "$service_path" "$service")
                    ;;
                typescript)
                    analysis=$(analyze_typescript_service "$service_path" "$service")
                    ;;
                *)
                    continue
                    ;;
            esac

            # Cache the analysis
            save_service_analysis "$service" "analysis" "$analysis"
        fi

        # Extract dependencies from analysis
        local source_service="$service"

        # Extract HTTP/fetch call targets
        local targets=""
        if [[ "$service_type" == "python" ]]; then
            targets=$(echo "$analysis" | jq -r '.http_calls.targets[]? // empty' 2>/dev/null || true)
        else
            targets=$(echo "$analysis" | jq -r '.fetch_calls.targets[]? // empty' 2>/dev/null || true)
        fi

        # Create dependency edges for HTTP targets
        while IFS= read -r target; do
            [[ -z "$target" ]] && continue

            # Get evidence (first call) - simplified
            local evidence_file=""
            if [[ "$service_type" == "python" ]]; then
                evidence_file=$(echo "$analysis" | jq -r '.http_calls.calls[0].file // "unknown"' 2>/dev/null || echo "unknown")
            else
                evidence_file=$(echo "$analysis" | jq -r '.fetch_calls.calls[0].file // "unknown"' 2>/dev/null || echo "unknown")
            fi

            local dep_json
            dep_json=$(jq -n \
                --arg source "$source_service" \
                --arg target "$target" \
                --arg type "http" \
                --arg evidence_file "$evidence_file" \
                '{source: $source, target: $target, type: $type, evidence: {file: $evidence_file}}')
            dependencies+=("$dep_json")
        done <<< "$targets"

        # Check for database dependencies (Python only)
        if [[ "$service_type" == "python" ]]; then
            local db_type
            db_type=$(echo "$analysis" | jq -r '.database.db_type // "unknown"' 2>/dev/null || echo "unknown")
            if [[ "$db_type" == "postgres" ]]; then
                local db_dep
                db_dep=$(jq -n \
                    --arg source "$source_service" \
                    '{source: $source, target: "postgres", type: "database", evidence: {type: "asyncpg/sqlalchemy"}}')
                dependencies+=("$db_dep")
            fi
        fi
    done

    # Build final graph structure using temp files to avoid argument length issues
    local services_json
    services_json=$(printf '%s\n' "${services[@]}" | jq -R . | jq -s '.')

    local deps_json="[]"
    if [[ ${#dependencies[@]} -gt 0 ]]; then
        # Write deps to temp file to avoid arg list too long
        local temp_deps
        temp_deps=$(mktemp)
        printf '%s\n' "${dependencies[@]}" > "$temp_deps"
        deps_json=$(jq -s '.' "$temp_deps")
        rm -f "$temp_deps"
    fi

    local graph
    graph=$(jq -n \
        --argjson services "$services_json" \
        --argjson dependencies "$deps_json" \
        --arg timestamp "$(date -Iseconds)" \
        '{
            services: $services,
            dependencies: $dependencies,
            last_updated: $timestamp
        }')

    # Save to cache
    save_graph "$graph"

    echo "$graph"
}

# Get upstream dependencies (what does this service depend on)
get_upstream() {
    local service="$1"

    local graph
    graph=$(get_cached_graph)

    if [[ "$graph" == "{}" ]]; then
        echo '{"service": "'"$service"'", "upstream": [], "error": "Graph not built. Run analyze_dependencies first."}'
        return 1
    fi

    # Find all dependencies where source == service
    local upstream
    upstream=$(echo "$graph" | jq --arg s "$service" '[.dependencies[] | select(.source == $s)]')

    jq -n \
        --arg service "$service" \
        --argjson upstream "$upstream" \
        '{service: $service, upstream: $upstream}'
}

# Get downstream dependencies (what depends on this service)
get_downstream() {
    local service="$1"

    local graph
    graph=$(get_cached_graph)

    if [[ "$graph" == "{}" ]]; then
        echo '{"service": "'"$service"'", "downstream": [], "error": "Graph not built. Run analyze_dependencies first."}'
        return 1
    fi

    # Find all dependencies where target == service
    local downstream
    downstream=$(echo "$graph" | jq --arg s "$service" '[.dependencies[] | select(.target == $s)]')

    jq -n \
        --arg service "$service" \
        --argjson downstream "$downstream" \
        '{service: $service, downstream: $downstream}'
}

# Print human-readable graph summary
print_graph_summary() {
    local graph="$1"

    echo "=== Dependency Graph Summary ==="
    echo ""

    local services
    services=$(echo "$graph" | jq -r '.services[]')
    echo "Services:"
    while IFS= read -r service; do
        local type
        type=$(get_service_type "$service")
        echo "  - $service ($type)"
    done <<< "$services"

    echo ""
    echo "Dependencies:"

    local deps
    deps=$(echo "$graph" | jq -c '.dependencies[]?')
    if [[ -z "$deps" ]]; then
        echo "  (none detected)"
    else
        while IFS= read -r dep; do
            local source target dep_type
            source=$(echo "$dep" | jq -r '.source')
            target=$(echo "$dep" | jq -r '.target')
            dep_type=$(echo "$dep" | jq -r '.type')
            echo "  - $source → $target ($dep_type)"
        done <<< "$deps"
    fi

    echo ""
    local timestamp
    timestamp=$(echo "$graph" | jq -r '.last_updated // "unknown"')
    echo "Last updated: $timestamp"
}
