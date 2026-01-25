#!/usr/bin/env bash
# Cache utilities for Dependency Graph MCP

# Cache directory (set by main script or default)
CACHE_DIR="${CACHE_DIR:-$(dirname "${BASH_SOURCE[0]}")/../.cache}"

# Cache file paths
GRAPH_CACHE="${CACHE_DIR}/dependency-graph.json"
SERVICES_CACHE="${CACHE_DIR}/services"

# Initialize cache directory structure
init_cache() {
    mkdir -p "$CACHE_DIR"
    mkdir -p "$SERVICES_CACHE"
}

# Get cached graph if exists and not stale
get_cached_graph() {
    if [[ -f "$GRAPH_CACHE" ]]; then
        cat "$GRAPH_CACHE"
    else
        echo "{}"
    fi
}

# Save graph to cache
save_graph() {
    local graph="$1"
    init_cache
    echo "$graph" > "$GRAPH_CACHE"
}

# Get service cache directory
get_service_cache_dir() {
    local service="$1"
    echo "${SERVICES_CACHE}/${service}"
}

# Save service analysis result
save_service_analysis() {
    local service="$1"
    local analysis_type="$2"  # imports, http-calls, fetch-calls
    local data="$3"

    local service_cache
    service_cache=$(get_service_cache_dir "$service")
    mkdir -p "$service_cache"

    echo "$data" > "${service_cache}/${analysis_type}.json"
}

# Get service analysis result
get_service_analysis() {
    local service="$1"
    local analysis_type="$2"

    local cache_file
    cache_file="$(get_service_cache_dir "$service")/${analysis_type}.json"

    if [[ -f "$cache_file" ]]; then
        cat "$cache_file"
    else
        echo "{}"
    fi
}

# Check if cache is stale (based on git status)
is_cache_stale() {
    local service="$1"
    local service_path="$2"
    local cache_file
    cache_file="$(get_service_cache_dir "$service")/imports.json"

    # No cache = stale
    if [[ ! -f "$cache_file" ]]; then
        return 0  # true, is stale
    fi

    # Check if any files in service changed since cache
    local cache_time
    cache_time=$(stat -c %Y "$cache_file" 2>/dev/null || echo 0)

    # Find newest file in service directory
    local newest_file
    newest_file=$(find "$service_path" -type f \( -name "*.py" -o -name "*.ts" -o -name "*.tsx" \) -newer "$cache_file" 2>/dev/null | head -1)

    if [[ -n "$newest_file" ]]; then
        return 0  # true, is stale
    fi

    return 1  # false, not stale
}

# Clear all caches
clear_cache() {
    rm -rf "${CACHE_DIR:?}"/*
    init_cache
}

# Get cache timestamp
get_cache_timestamp() {
    if [[ -f "$GRAPH_CACHE" ]]; then
        stat -c %Y "$GRAPH_CACHE" 2>/dev/null || echo 0
    else
        echo 0
    fi
}

# Format timestamp for display
format_timestamp() {
    local ts="$1"
    if [[ "$ts" == "0" ]]; then
        echo "never"
    else
        date -d "@$ts" "+%Y-%m-%d %H:%M:%S" 2>/dev/null || echo "unknown"
    fi
}
