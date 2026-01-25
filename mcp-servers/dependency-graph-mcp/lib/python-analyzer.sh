#!/usr/bin/env bash
# Python code analyzer for dependency detection
# Analyzes imports and HTTP client calls

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/cache.sh"

# Analyze Python imports in a service
# Output: JSON with internal, external, and service imports
analyze_python_imports() {
    local service_path="$1"
    local service_name="$2"

    # Find all Python files (exclude tests, migrations, __pycache__)
    local py_files
    py_files=$(find "$service_path" -name "*.py" \
        -not -path "*/__pycache__/*" \
        -not -path "*/tests/*" \
        -not -path "*/.venv/*" \
        -not -path "*/migrations/*" \
        2>/dev/null || true)

    if [[ -z "$py_files" ]]; then
        echo '{"internal": [], "external": [], "services": []}'
        return
    fi

    # Extract imports using grep
    local imports
    imports=$(echo "$py_files" | xargs grep -h "^import \|^from " 2>/dev/null | sort -u || true)

    # Categorize imports
    local internal=()
    local external=()

    # Get package name from service (e.g., fastapi-template -> fastapi_template)
    local package_name
    package_name=$(basename "$service_path" | tr '-' '_')

    while IFS= read -r line; do
        [[ -z "$line" ]] && continue

        # Extract module name
        local module=""
        if [[ "$line" =~ ^from[[:space:]]+([a-zA-Z0-9_\.]+)[[:space:]]+import ]]; then
            module="${BASH_REMATCH[1]}"
        elif [[ "$line" =~ ^import[[:space:]]+([a-zA-Z0-9_\.]+) ]]; then
            module="${BASH_REMATCH[1]}"
        fi

        [[ -z "$module" ]] && continue

        # Get top-level package
        local top_package="${module%%.*}"

        # Categorize
        if [[ "$top_package" == "$package_name" ]]; then
            # Internal import
            internal+=("$module")
        else
            # External import (standard library or third-party)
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

# Analyze HTTP client calls in Python service
# Output: JSON with detected HTTP calls and their targets
analyze_python_http_calls() {
    local service_path="$1"
    local service_name="$2"

    # Find all Python files
    local py_files
    py_files=$(find "$service_path" -name "*.py" \
        -not -path "*/__pycache__/*" \
        -not -path "*/.venv/*" \
        2>/dev/null || true)

    if [[ -z "$py_files" ]]; then
        echo '{"calls": [], "targets": []}'
        return
    fi

    local calls=()
    local targets=()

    # Search for HTTP client patterns
    # Pattern 1: httpx.get/post/put/delete/patch
    # Pattern 2: client.get/post/put/delete/patch (AsyncClient usage)
    # Pattern 3: response = await client.xxx(url)
    while IFS=: read -r file line_no content; do
        [[ -z "$file" ]] && continue

        # Skip commented lines (simple check for # at start after whitespace)
        if [[ "$content" =~ ^[[:space:]]*# ]]; then
            continue
        fi

        # Skip lines inside docstrings (heuristic: check for triple quotes)
        if [[ "$content" =~ ^\"\"\"|^\'\'\' ]]; then
            continue
        fi

        # Extract URL pattern if present
        local url_pattern=""
        if [[ "$content" =~ f\"([^\"]+)\" ]]; then
            url_pattern="${BASH_REMATCH[1]}"
        elif [[ "$content" =~ \"([^\"]+)\" ]]; then
            url_pattern="${BASH_REMATCH[1]}"
        fi

        # Determine HTTP method
        local method=""
        if [[ "$content" =~ \.(get|post|put|patch|delete)\( ]]; then
            method="${BASH_REMATCH[1]}"
        fi

        # Only record if we have both
        if [[ -n "$method" && -n "$url_pattern" ]]; then
            # Try to infer target service from URL
            local target="unknown"
            if [[ "$url_pattern" =~ settings\.([a-z_]+_url) ]]; then
                # Extract service name from settings variable
                local setting_name="${BASH_REMATCH[1]}"
                target="${setting_name%_url}"
                target="${target//_/-}"  # auth_service -> auth-service
            elif [[ "$url_pattern" =~ https?://([^/]+) ]]; then
                target="${BASH_REMATCH[1]}"
            fi

            # Get relative file path
            local rel_file="${file#"$service_path"/}"

            # Use jq to properly escape strings
            local call_json
            call_json=$(jq -n \
                --arg file "$rel_file" \
                --argjson line "$line_no" \
                --arg method "$method" \
                --arg url "$url_pattern" \
                --arg target "$target" \
                '{file: $file, line: $line, method: $method, url_pattern: $url, target: $target}')
            calls+=("$call_json")

            if [[ "$target" != "unknown" ]] && [[ ! " ${targets[*]} " =~ " ${target} " ]]; then
                targets+=("$target")
            fi
        fi
    done < <(echo "$py_files" | xargs grep -n "\.get\|\.post\|\.put\|\.patch\|\.delete" 2>/dev/null || true)

    # Format as JSON
    local calls_json
    local targets_json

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

    jq -n \
        --argjson calls "$calls_json" \
        --argjson targets "$targets_json" \
        '{calls: $calls, targets: $targets}'
}

# Detect database connections in Python service
# Output: JSON with database connection info
analyze_python_database() {
    local service_path="$1"

    # Look for SQLAlchemy/asyncpg patterns
    local has_sqlalchemy=false
    local has_asyncpg=false
    local db_type="unknown"

    # Check pyproject.toml for database dependencies
    if [[ -f "${service_path}/pyproject.toml" ]]; then
        if grep -q "sqlmodel\|sqlalchemy" "${service_path}/pyproject.toml" 2>/dev/null; then
            has_sqlalchemy=true
        fi
        if grep -q "asyncpg" "${service_path}/pyproject.toml" 2>/dev/null; then
            has_asyncpg=true
            db_type="postgres"
        fi
    fi

    # Look for DATABASE_URL or similar in config
    local db_url_pattern=""
    if grep -rq "DATABASE_URL\|database_url\|postgresql" "$service_path" 2>/dev/null; then
        db_type="postgres"
    fi

    jq -n \
        --argjson has_sqlalchemy "$has_sqlalchemy" \
        --argjson has_asyncpg "$has_asyncpg" \
        --arg db_type "$db_type" \
        '{has_sqlalchemy: $has_sqlalchemy, has_asyncpg: $has_asyncpg, db_type: $db_type}'
}

# Full Python service analysis
# Combines imports, HTTP calls, and database detection
analyze_python_service() {
    local service_path="$1"
    local service_name="$2"

    local imports
    local http_calls
    local database

    imports=$(analyze_python_imports "$service_path" "$service_name")
    http_calls=$(analyze_python_http_calls "$service_path" "$service_name")
    database=$(analyze_python_database "$service_path")

    # Combine results
    jq -n \
        --argjson imports "$imports" \
        --argjson http_calls "$http_calls" \
        --argjson database "$database" \
        --arg service "$service_name" \
        --arg type "python" \
        '{
            service: $service,
            type: $type,
            imports: $imports,
            http_calls: $http_calls,
            database: $database
        }'
}
