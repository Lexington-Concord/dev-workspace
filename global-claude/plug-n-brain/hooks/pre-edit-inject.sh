#!/bin/bash
# PreToolUse hook: Inject relevant coding patterns before Edit/Write operations
#
# This hook runs automatically BEFORE Edit or Write tool usage.
# It receives JSON input via stdin containing tool execution details.
#
# Behavior:
# - Python files: Injects relevant patterns from plug-n-brain knowledge base
# - Other files: skipped (exit 0)
#
# Output goes to stderr so it appears in the conversation context.

set -euo pipefail

# Read JSON input from stdin
INPUT=$(cat)

# Extract file path and tool name using jq
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')
TOOL_NAME=$(echo "$INPUT" | jq -r '.tool_name // empty')

# Only process Edit and Write tools
if [[ "$TOOL_NAME" != "Edit" && "$TOOL_NAME" != "Write" ]]; then
    exit 0
fi

# Skip if no file path
if [[ -z "$FILE_PATH" ]]; then
    exit 0
fi

# Only process Python files (for now)
if [[ "$FILE_PATH" != *.py ]]; then
    exit 0
fi

# Locate plug-n-brain installation
# Try symlinked location first, then development location
if [[ -d "$HOME/.claude/plug-n-brain/lib" ]]; then
    BRAIN_DIR="$HOME/.claude/plug-n-brain"
elif [[ -n "${CLAUDE_PROJECT_DIR:-}" && -d "$CLAUDE_PROJECT_DIR/global-claude/plug-n-brain/lib" ]]; then
    BRAIN_DIR="$CLAUDE_PROJECT_DIR/global-claude/plug-n-brain"
else
    # plug-n-brain not found, skip silently
    exit 0
fi

# Run the injector - output goes to stderr for conversation injection
# The injector handles its own error handling, so we always exit 0
python3 "$BRAIN_DIR/lib/injector.py" --file "$FILE_PATH" 2>&1 || true

# Non-blocking - always succeed
exit 0
