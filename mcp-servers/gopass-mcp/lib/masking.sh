#!/usr/bin/env bash
# Secret masking utilities for Gopass MCP server

# Mask a secret value for safe display
# Shows first 4 and last 4 characters, masks the middle
mask_secret() {
    local value="$1"
    local length=${#value}

    # For short secrets, fully mask
    if [[ $length -le 8 ]]; then
        echo "********"
        return
    fi

    # Show first 4 and last 4 chars
    local prefix="${value:0:4}"
    local suffix="${value: -4}"
    local masked_length=$((length - 8))
    local masked_chars
    masked_chars=$(printf '*%.0s' $(seq 1 $masked_length))

    echo "${prefix}${masked_chars}${suffix}"
}

# Check if a path should be fully masked (no partial reveal)
should_full_mask() {
    local path="$1"

    # Patterns that should always be fully masked
    case "$path" in
        */password|*/secret|*/key|*/token|*/credential*)
            return 0
            ;;
    esac

    return 1
}

# Apply appropriate masking based on path and settings
apply_masking() {
    local value="$1"
    local path="$2"
    local unsafe="${3:-false}"

    if [[ "$unsafe" == "true" ]]; then
        echo "$value"
        return
    fi

    if should_full_mask "$path"; then
        echo "********"
    else
        mask_secret "$value"
    fi
}
