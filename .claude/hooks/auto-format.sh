#!/bin/bash
# PostToolUse hook: Auto-format Python and TypeScript files after Edit/Write
#
# This hook runs automatically after Edit or Write tool usage.
# It receives JSON input via stdin containing tool execution details.
#
# Behavior:
# - Python: ruff check --fix + ruff format, blocks if unfixable violations remain
# - TypeScript: biome check --write, blocks if unfixable violations remain
# - Other files: skipped (exit 0)

# Read JSON input from stdin and extract file path
FILE_PATH=$(jq -r '.tool_input.file_path' <&0)

# Change to project directory
cd "$CLAUDE_PROJECT_DIR" || exit 1

# ===== Python files =====
if [[ "$FILE_PATH" == *.py ]]; then
    # Run ruff check with auto-fix (fixes safe violations automatically)
    uv run ruff check --fix "$FILE_PATH" 2>&1 || true
    # Run ruff format (formats code to match style guide)
    uv run ruff format "$FILE_PATH" 2>&1 || true

    # Check for remaining violations after auto-fix
    VIOLATIONS=$(uv run ruff check "$FILE_PATH" --output-format=json 2>/dev/null | jq 'length' 2>/dev/null || echo "0")

    if [[ "$VIOLATIONS" -gt 0 ]]; then
        echo ""
        echo "=========================================="
        echo "ERROR: $VIOLATIONS ruff violations remain after auto-fix"
        echo "=========================================="
        echo ""
        uv run ruff check "$FILE_PATH" 2>&1
        echo ""
        echo "Fix these issues before continuing."
        echo "=========================================="
        exit 1  # Blocking - agent must address issues
    fi

    exit 0
fi

# ===== TypeScript/JavaScript files =====
if [[ "$FILE_PATH" =~ \.(ts|tsx|js|jsx)$ ]]; then
    # Find project root (where package.json is)
    DIR=$(dirname "$FILE_PATH")
    while [[ "$DIR" != "/" && ! -f "$DIR/package.json" ]]; do
        DIR=$(dirname "$DIR")
    done

    if [[ -f "$DIR/package.json" ]]; then
        cd "$DIR" || exit 1

        # Get relative path from project root
        REL_PATH="${FILE_PATH#$DIR/}"

        # Run biome check with auto-write (fixes safe issues)
        npx @biomejs/biome check --write "$REL_PATH" 2>&1 || true

        # Check for remaining violations
        if ! npx @biomejs/biome check "$REL_PATH" 2>/dev/null; then
            echo ""
            echo "=========================================="
            echo "ERROR: Biome violations remain after auto-fix"
            echo "=========================================="
            echo ""
            npx @biomejs/biome check "$REL_PATH" 2>&1
            echo ""
            echo "Fix these issues before continuing."
            echo "=========================================="
            exit 1  # Blocking - agent must address issues
        fi
    fi

    exit 0
fi

# ===== Other files =====
# Not a Python or TypeScript file, skip formatting
exit 0
