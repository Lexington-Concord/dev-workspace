#!/bin/bash
# Session-end hook: Extract learning patterns from the session
#
# This hook is called at session end (by /session-done or manually).
# It collects session context and uses Ollama to extract new patterns.
#
# Behavior:
# - Checks if Ollama is available (skips gracefully if not)
# - Collects files edited, ruff violations, etc.
# - Extracts patterns using local LLM
# - Saves to learning/pending/ for user approval
#
# Output goes to stderr so it appears in the conversation.
#
# Usage:
#   ./session-end-learn.sh [repo_path]
#
# Environment:
#   CLAUDE_PROJECT_DIR - Project directory (optional, uses cwd)
#   SKIP_LEARNING - Set to "1" to skip learning

set -euo pipefail

# Configuration
TIMEOUT_SECONDS=120

# Skip if explicitly disabled
if [[ "${SKIP_LEARNING:-}" == "1" ]]; then
    echo "Learning skipped (SKIP_LEARNING=1)" >&2
    exit 0
fi

# Determine repo path
REPO_PATH="${1:-${CLAUDE_PROJECT_DIR:-$(pwd)}}"

# Locate plug-n-brain installation
if [[ -d "$HOME/.claude/plug-n-brain/lib" ]]; then
    BRAIN_DIR="$HOME/.claude/plug-n-brain"
elif [[ -n "${CLAUDE_PROJECT_DIR:-}" && -d "$CLAUDE_PROJECT_DIR/global-claude/plug-n-brain/lib" ]]; then
    BRAIN_DIR="$CLAUDE_PROJECT_DIR/global-claude/plug-n-brain"
elif [[ -d "$(dirname "$0")/../lib" ]]; then
    BRAIN_DIR="$(cd "$(dirname "$0")/.." && pwd)"
else
    echo "plug-n-brain not found, skipping learning" >&2
    exit 0
fi

# Load OLLAMA_ENDPOINT from config file if not set
if [[ -z "${OLLAMA_ENDPOINT:-}" ]]; then
    CONFIG_FILE="$BRAIN_DIR/config/settings.json"
    if [[ -f "$CONFIG_FILE" ]]; then
        OLLAMA_ENDPOINT=$(python3 -c "import json; print(json.load(open('$CONFIG_FILE')).get('ollama',{}).get('endpoint',''))" 2>/dev/null || echo "")
    fi
fi
export OLLAMA_ENDPOINT="${OLLAMA_ENDPOINT:-http://localhost:11434}"

# Check if Ollama is available (quick check)
if ! curl -s --connect-timeout 2 "$OLLAMA_ENDPOINT/api/tags" >/dev/null 2>&1; then
    echo "Ollama not available at $OLLAMA_ENDPOINT, skipping learning" >&2
    exit 0
fi

echo "" >&2
echo "🧠 Running learning extraction..." >&2

# Run the learner with timeout
# Output goes to stderr for conversation visibility
cd "$REPO_PATH"
if timeout "$TIMEOUT_SECONDS" python3 "$BRAIN_DIR/lib/learner.py" 2>&1; then
    exit 0
else
    EXIT_CODE=$?
    if [[ $EXIT_CODE -eq 124 ]]; then
        echo "Learning timed out after ${TIMEOUT_SECONDS}s" >&2
    else
        echo "Learning extraction completed with warnings" >&2
    fi
    # Non-blocking - always succeed
    exit 0
fi
