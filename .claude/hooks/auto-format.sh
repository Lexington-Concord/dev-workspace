#!/bin/bash
# PostToolUse hook: Auto-format Python files after Edit/Write
#
# This hook runs automatically after Edit or Write tool usage.
# It receives JSON input via stdin containing tool execution details.

# Read JSON input from stdin and extract file path
FILE_PATH=$(jq -r '.tool_input.file_path' <&0)

# Only process Python files
if [[ "$FILE_PATH" == *.py ]]; then
    # Change to project directory to ensure uv uses correct virtual environment
    cd "$CLAUDE_PROJECT_DIR" || exit 1

    # Run ruff check with auto-fix (fixes safe violations automatically)
    if uv run ruff check --fix "$FILE_PATH" 2>&1; then
        # Run ruff format (formats code to match style guide)
        uv run ruff format "$FILE_PATH" 2>&1
    fi

    # Exit 0 (non-blocking) even if ruff found unfixable violations
    # This allows Claude to continue working and address issues iteratively
    exit 0
else
    # Not a Python file, skip formatting
    exit 0
fi
