#!/usr/bin/env bash
# Security utilities for DevSpace MCP server

# Allowed services for operations
ALLOWED_SERVICES=("backend" "frontend" "postgres" "postgres-mcp" "all")

# Allowed commands for container_exec
ALLOWED_COMMANDS=("ls" "cat" "head" "tail" "ps" "env" "whoami" "pwd" "find" "grep" "df" "du")

# Validate service name
validate_service() {
    local service="$1"
    for allowed in "${ALLOWED_SERVICES[@]}"; do
        if [[ "$service" == "$allowed" ]]; then
            return 0
        fi
    done
    return 1
}

# Validate command for container_exec
validate_command() {
    local cmd="$1"
    # Get the base command (first word)
    local base_cmd="${cmd%% *}"

    for allowed in "${ALLOWED_COMMANDS[@]}"; do
        if [[ "$base_cmd" == "$allowed" ]]; then
            return 0
        fi
    done
    return 1
}

# Check for dangerous patterns in command
check_dangerous_patterns() {
    local cmd="$1"

    # Block command chaining and dangerous characters
    # Using case for more reliable pattern matching
    case "$cmd" in
        *\;*|*\|*|*\&*|*\`*|*\$\(*|*\>*|*\<*)
            echo "Command contains dangerous characters"
            return 1
            ;;
    esac

    return 0
}

# Get label selector for a service
get_service_selector() {
    local service="$1"

    case "$service" in
        backend)
            echo "app.kubernetes.io/name=devspace-app"
            ;;
        frontend)
            echo "app.kubernetes.io/component=frontend"
            ;;
        postgres)
            echo "app=postgres"
            ;;
        postgres-mcp)
            echo "app.kubernetes.io/component=postgres-mcp"
            ;;
        *)
            echo ""
            return 1
            ;;
    esac
}

# Get container name for a service
get_container_name() {
    local service="$1"

    case "$service" in
        backend)
            echo "api"
            ;;
        frontend)
            echo "ui"
            ;;
        postgres)
            echo "postgres"
            ;;
        postgres-mcp)
            echo "mcp"
            ;;
        *)
            echo ""
            return 1
            ;;
    esac
}
