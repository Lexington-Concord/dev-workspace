#!/usr/bin/env bash
# Security validation for CI Runner MCP

# Workspace root (absolute path)
WORKSPACE_ROOT="/home/matthew/workspace/meta-work"

# Allowed service paths (relative to workspace root)
ALLOWED_SERVICE_PATHS=(
    "fastapi-template"
    "react-template"
)

# Validate service path is in allowlist
validate_service_path() {
    local path="$1"

    for allowed in "${ALLOWED_SERVICE_PATHS[@]}"; do
        if [[ "$path" == "$allowed" ]]; then
            return 0
        fi
    done

    echo "Error: Invalid service path '$path'"
    echo "Allowed: ${ALLOWED_SERVICE_PATHS[*]}"
    return 1
}

# Get absolute path for service
get_service_abs_path() {
    local service_path="$1"
    echo "${WORKSPACE_ROOT}/${service_path}"
}

# Detect template type (python or typescript)
# Returns: "python" | "typescript" | "unknown"
detect_template_type() {
    local service_path="$1"
    local abs_path
    abs_path=$(get_service_abs_path "$service_path")

    if [[ -f "${abs_path}/pyproject.toml" ]]; then
        echo "python"
    elif [[ -f "${abs_path}/package.json" ]]; then
        echo "typescript"
    else
        echo "unknown"
    fi
}

# Validate test path (optional, basic safety check)
validate_test_path() {
    local test_path="$1"

    # Empty is OK (run all tests)
    if [[ -z "$test_path" ]]; then
        return 0
    fi

    # Block dangerous patterns
    case "$test_path" in
        *\;*|*\|*|*\&*|*\`*|*\$\(*|*\>*|*\<*)
            echo "Error: Test path contains dangerous characters"
            return 1
            ;;
        /*)
            echo "Error: Test path must be relative, not absolute"
            return 1
            ;;
    esac

    return 0
}
