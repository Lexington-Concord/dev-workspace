#!/usr/bin/env bash
# TypeScript code analyzer for dependency detection
# Analyzes imports and fetch/API calls

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/cache.sh"

# Analyze TypeScript imports in a service
# Output: JSON with internal, external, and service imports
analyze_typescript_imports() {
    local service_path="$1"
    local service_name="$2"

    # Find all TypeScript files (exclude node_modules, dist, coverage)
    local ts_files
    ts_files=$(find "$service_path" -type f \( -name "*.ts" -o -name "*.tsx" \) \
        -not -path "*/node_modules/*" \
        -not -path "*/dist/*" \
        -not -path "*/.templatized/*" \
        -not -path "*/coverage/*" \
        2>/dev/null || true)

    if [[ -z "$ts_files" ]]; then
        echo '{"internal": [], "external": [], "services": []}'
        return
    fi

    # Extract imports using grep
    local imports
    imports=$(echo "$ts_files" | xargs grep -h "^import \|^import{" 2>/dev/null | sort -u || true)

    # Categorize imports
    local internal=()
    local external=()

    while IFS= read -r line; do
        [[ -z "$line" ]] && continue

        # Extract module path from import statement
        local module=""
        if [[ "$line" =~ from[[:space:]]+[\'\"]([@a-zA-Z0-9_\./-]+)[\'\"] ]]; then
            module="${BASH_REMATCH[1]}"
        elif [[ "$line" =~ import[[:space:]]+[\'\"]([@a-zA-Z0-9_\./-]+)[\'\"] ]]; then
            module="${BASH_REMATCH[1]}"
        fi

        [[ -z "$module" ]] && continue

        # Categorize
        if [[ "$module" =~ ^\.\. ]] || [[ "$module" =~ ^\.\/ ]] || [[ "$module" =~ ^@/ ]]; then
            # Internal import (relative or alias paths)
            internal+=("$module")
        else
            # External import (npm package)
            # Get top-level package (handle scoped packages like @tanstack/react-query)
            local top_package="$module"
            if [[ "$module" =~ ^@ ]]; then
                # Scoped package - take first two parts
                top_package=$(echo "$module" | cut -d'/' -f1-2)
            else
                # Regular package - take first part
                top_package="${module%%/*}"
            fi
            external+=("$top_package")
        fi
    done <<< "$imports"

    # Deduplicate and format as JSON
    local internal_json
    local external_json

    internal_json=$(printf '%s\n' "${internal[@]}" 2>/dev/null | sort -u | jq -R . | jq -s '.' || echo '[]')
    external_json=$(printf '%s\n' "${external[@]}" 2>/dev/null | sort -u | jq -R . | jq -s '.' || echo '[]')

    jq -n \
        --argjson internal "$internal_json" \
        --argjson external "$external_json" \
        '{internal: $internal, external: $external, services: []}'
}

# Analyze fetch/API calls in TypeScript service
# Output: JSON with detected API calls and their targets
analyze_typescript_fetch_calls() {
    local service_path="$1"
    local service_name="$2"

    # Find all TypeScript files
    local ts_files
    ts_files=$(find "$service_path" -type f \( -name "*.ts" -o -name "*.tsx" \) \
        -not -path "*/node_modules/*" \
        -not -path "*/dist/*" \
        -not -path "*/.templatized/*" \
        -not -path "*/mocks/*" \
        2>/dev/null || true)

    if [[ -z "$ts_files" ]]; then
        echo '{"calls": [], "targets": [], "api_patterns": []}'
        return
    fi

    local calls=()
    local targets=()
    local api_patterns=()

    # Search for fetch patterns
    # Pattern 1: fetch(url, ...)
    # Pattern 2: fetchApi(endpoint, ...)
    # Pattern 3: fetchApiFormData(endpoint, ...)
    while IFS=: read -r file line_no content; do
        [[ -z "$file" ]] && continue

        # Skip commented lines
        if [[ "$content" =~ ^[[:space:]]*// ]]; then
            continue
        fi

        # Extract the fetch pattern
        local pattern=""
        local endpoint=""

        if [[ "$content" =~ fetchApi\([\'\"](/[a-zA-Z0-9_/-]+)[\'\"] ]]; then
            pattern="fetchApi"
            endpoint="${BASH_REMATCH[1]}"
        elif [[ "$content" =~ fetchApiFormData\([\'\"](/[a-zA-Z0-9_/-]+)[\'\"] ]]; then
            pattern="fetchApiFormData"
            endpoint="${BASH_REMATCH[1]}"
        elif [[ "$content" =~ fetch\([\'\"]\$\{API_BASE_URL\}([^\'\"]+)[\'\"] ]]; then
            pattern="fetch"
            endpoint="${BASH_REMATCH[1]}"
        elif [[ "$content" =~ fetch\(\`\$\{API_BASE_URL\}\$\{([^\}]+)\}\` ]]; then
            pattern="fetch"
            endpoint="\${${BASH_REMATCH[1]}}"
        fi

        if [[ -n "$pattern" ]]; then
            # Get relative file path
            local rel_file="${file#"$service_path"/}"

            # Use jq to properly escape strings
            local call_json
            call_json=$(jq -n \
                --arg file "$rel_file" \
                --argjson line "$line_no" \
                --arg pattern "$pattern" \
                --arg endpoint "$endpoint" \
                '{file: $file, line: $line, pattern: $pattern, endpoint: $endpoint}')
            calls+=("$call_json")

            if [[ -n "$endpoint" ]] && [[ ! " ${api_patterns[*]} " =~ " ${endpoint} " ]]; then
                api_patterns+=("$endpoint")
            fi
        fi
    done < <(echo "$ts_files" | xargs grep -n "fetchApi\|fetchApiFormData\|fetch(" 2>/dev/null || true)

    # Check for API_BASE_URL to determine backend target
    if grep -rq "API_BASE_URL\|VITE_API_URL" "$service_path/src" 2>/dev/null; then
        targets+=("fastapi-template")  # Default backend target
    fi

    # Format as JSON
    local calls_json
    local targets_json
    local patterns_json

    if [[ ${#calls[@]} -gt 0 ]]; then
        calls_json=$(printf '%s\n' "${calls[@]}" | jq -s '.')
    else
        calls_json="[]"
    fi

    if [[ ${#targets[@]} -gt 0 ]]; then
        targets_json=$(printf '%s\n' "${targets[@]}" | jq -R . | jq -s '.')
    else
        targets_json="[]"
    fi

    if [[ ${#api_patterns[@]} -gt 0 ]]; then
        patterns_json=$(printf '%s\n' "${api_patterns[@]}" | jq -R . | jq -s '.')
    else
        patterns_json="[]"
    fi

    jq -n \
        --argjson calls "$calls_json" \
        --argjson targets "$targets_json" \
        --argjson api_patterns "$patterns_json" \
        '{calls: $calls, targets: $targets, api_patterns: $api_patterns}'
}

# Get package.json dependencies
analyze_package_json() {
    local service_path="$1"

    local pkg_file="${service_path}/package.json"
    if [[ ! -f "$pkg_file" ]]; then
        echo '{"dependencies": [], "devDependencies": []}'
        return
    fi

    local deps
    local dev_deps

    deps=$(jq -r '.dependencies // {} | keys | .[]' "$pkg_file" 2>/dev/null | jq -R . | jq -s '.' || echo '[]')
    dev_deps=$(jq -r '.devDependencies // {} | keys | .[]' "$pkg_file" 2>/dev/null | jq -R . | jq -s '.' || echo '[]')

    jq -n \
        --argjson dependencies "$deps" \
        --argjson devDependencies "$dev_deps" \
        '{dependencies: $dependencies, devDependencies: $devDependencies}'
}

# Full TypeScript service analysis
# Combines imports, fetch calls, and package.json
analyze_typescript_service() {
    local service_path="$1"
    local service_name="$2"

    local imports
    local fetch_calls
    local package

    imports=$(analyze_typescript_imports "$service_path" "$service_name")
    fetch_calls=$(analyze_typescript_fetch_calls "$service_path" "$service_name")
    package=$(analyze_package_json "$service_path")

    # Combine results
    jq -n \
        --argjson imports "$imports" \
        --argjson fetch_calls "$fetch_calls" \
        --argjson package "$package" \
        --arg service "$service_name" \
        --arg type "typescript" \
        '{
            service: $service,
            type: $type,
            imports: $imports,
            fetch_calls: $fetch_calls,
            package: $package
        }'
}
