#!/usr/bin/env bash
# Security validation and service discovery for Dependency Graph MCP

# Workspace root (absolute path)
WORKSPACE_ROOT="/home/matthew/workspace/meta-work"

# Allowed service names for validation
ALLOWED_SERVICES=("fastapi-template" "react-template" "postgres")

# Validate service name is in allowlist
validate_service() {
    local service="$1"

    for allowed in "${ALLOWED_SERVICES[@]}"; do
        if [[ "$service" == "$allowed" ]]; then
            return 0
        fi
    done

    echo "Error: Invalid service '$service'"
    echo "Allowed: ${ALLOWED_SERVICES[*]}"
    return 1
}

# Get absolute path for service
get_service_path() {
    local service="$1"

    case "$service" in
        fastapi-template) echo "${WORKSPACE_ROOT}/fastapi-template" ;;
        react-template) echo "${WORKSPACE_ROOT}/react-template" ;;
        postgres) echo "" ;;  # No path for database
        *) echo ""; return 1 ;;
    esac
}

# Get service type (python, typescript, database, mcp)
get_service_type() {
    local service="$1"

    case "$service" in
        fastapi-template) echo "python" ;;
        react-template) echo "typescript" ;;
        postgres) echo "database" ;;
        *) echo "unknown"; return 1 ;;
    esac
}

# List all registered services
list_services() {
    echo "${ALLOWED_SERVICES[@]}"
}

# Check if service has analyzable code (python or typescript)
is_analyzable_service() {
    local service="$1"
    local type
    type=$(get_service_type "$service")

    [[ "$type" == "python" || "$type" == "typescript" ]]
}

# Validate change description (basic safety check)
validate_change_description() {
    local change="$1"

    # Block dangerous patterns in change descriptions
    case "$change" in
        *\;*|*\|*|*\&*|*\`*|*\$\(*)
            echo "Error: Change description contains dangerous characters"
            return 1
            ;;
    esac

    return 0
}
