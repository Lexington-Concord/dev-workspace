#!/usr/bin/env bash
# Security utilities for Gopass MCP server

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Load allowed paths configuration
load_allowed_paths() {
    local config="$SCRIPT_DIR/config/allowed_paths.json"
    if [[ -f "$config" ]]; then
        cat "$config"
    else
        echo '{"rules":[],"default_policy":"deny"}'
    fi
}

# Validate secret path against allowlist
validate_secret_path() {
    local path="$1"
    local config
    config=$(load_allowed_paths)

    # Check for path traversal attempts
    if [[ "$path" =~ \.\. ]] || [[ "$path" =~ ^/ ]]; then
        echo "Error: Path traversal detected in '$path'"
        return 1
    fi

    # Check for dangerous shell characters
    case "$path" in
        *\;*|*\|*|*\&*|*\`*|*\$\(*|*\>*|*\<*)
            echo "Error: Path contains dangerous characters"
            return 1
            ;;
    esac

    # Check against allowlist rules
    local rules default_policy
    rules=$(echo "$config" | jq -c '.rules // []')
    default_policy=$(echo "$config" | jq -r '.default_policy // "deny"')

    # Check each rule
    while IFS= read -r rule; do
        [[ -z "$rule" ]] && continue
        local prefix allowed
        prefix=$(echo "$rule" | jq -r '.prefix')
        allowed=$(echo "$rule" | jq -r '.allowed')

        if [[ "$path" == "$prefix"* ]]; then
            if [[ "$allowed" == "true" ]]; then
                return 0
            else
                local reason
                reason=$(echo "$rule" | jq -r '.reason // "Access denied"')
                echo "Error: Path '$path' blocked - $reason"
                return 1
            fi
        fi
    done < <(echo "$rules" | jq -c '.[]')

    # Apply default policy
    if [[ "$default_policy" == "allow" ]]; then
        return 0
    else
        echo "Error: Path '$path' not in allowlist (default policy: deny)"
        return 1
    fi
}

# Check for dangerous patterns in value
check_dangerous_value() {
    local value="$1"

    # Block obvious command injection attempts
    case "$value" in
        *\`*|*\$\(*)
            echo "Error: Value contains shell execution patterns"
            return 1
            ;;
    esac

    return 0
}

# Audit log entry
audit_log() {
    local operation="$1"
    local path="$2"
    local masked="${3:-true}"
    local cache_dir="${CACHE_DIR:-$SCRIPT_DIR/.cache}"
    local timestamp
    timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

    echo "$timestamp | $operation | $path | masked=$masked" >> "$cache_dir/audit.log"
}
