#!/usr/bin/env bash
# Security utilities for Memory MCP server

# Allowed memory categories
ALLOWED_CATEGORIES=("commands" "domain" "database" "architecture" "mistakes" "patterns")

# Validate category name
validate_category() {
    local category="$1"
    for allowed in "${ALLOWED_CATEGORIES[@]}"; do
        if [[ "$category" == "$allowed" ]]; then
            return 0
        fi
    done
    return 1
}

# Validate key (no path traversal, special characters)
validate_key() {
    local key="$1"

    # Must be non-empty
    if [[ -z "$key" ]]; then
        echo "Key cannot be empty"
        return 1
    fi

    # No path traversal
    if [[ "$key" == *".."* ]] || [[ "$key" == *"/"* ]] || [[ "$key" == *"\\"* ]]; then
        echo "Key contains invalid path characters"
        return 1
    fi

    # No SQL injection patterns
    case "$key" in
        *";"*|*"--"*|*"'"*|*"\""*)
            echo "Key contains invalid characters"
            return 1
            ;;
    esac

    return 0
}

# Sanitize value for SQLite (escape single quotes)
sanitize_value() {
    local value="$1"
    echo "${value//\'/\'\'}"
}

# Get category file path
get_category_file() {
    local category="$1"
    local memory_dir="${MEMORY_DIR:-.claude/domain}"

    case "$category" in
        commands)
            echo "$memory_dir/dev-commands.md"
            ;;
        domain)
            echo "$memory_dir/domain-glossary.md"
            ;;
        database)
            echo "$memory_dir/database-schema.md"
            ;;
        architecture)
            echo "$memory_dir/architecture.md"
            ;;
        mistakes)
            echo "$memory_dir/common-mistakes.md"
            ;;
        patterns)
            echo "$memory_dir/patterns.md"
            ;;
        *)
            echo ""
            return 1
            ;;
    esac
}
