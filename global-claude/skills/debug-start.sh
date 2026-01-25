#!/usr/bin/env bash
set -euo pipefail

# /debug-start skill
# Initialize a debug triage session

SCRIPTS_DIR="$HOME/.claude/scripts"

# Parse arguments
PROJECT=""
DEBUG=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --project)
            PROJECT="$2"
            shift 2
            ;;
        --debug)
            DEBUG=true
            shift
            ;;
        *)
            echo "Unknown option: $1"
            echo "Usage: /debug-start [--project N]"
            exit 1
            ;;
    esac
done

# Build Python command
PYTHON_ARGS=("$SCRIPTS_DIR/debug_session.py" "create" "--json")

if [[ -n "$PROJECT" ]]; then
    PYTHON_ARGS+=("--project" "$PROJECT")
fi

[[ "$DEBUG" == "true" ]] && echo "Running: ${PYTHON_ARGS[*]}"

# Execute and capture result
RESULT=$(python3 "${PYTHON_ARGS[@]}")
SESSION_PATH=$(echo "$RESULT" | python3 -c "import sys, json; print(json.load(sys.stdin)['session_path'])")

# Display output
echo ""
echo "Debug Session Started"
echo "====================="
echo ""
echo "Session file: $SESSION_PATH"
if [[ -n "$PROJECT" ]]; then
    echo "Project: $PROJECT"
fi
echo "Status: active"
echo ""
echo "Ready to track issues. As you work:"
echo "- Issues will be tracked in the session file"
echo "- Complex issues can be escalated to background agents"
echo "- Blockers can be deferred with context"
echo ""
echo "Run /debug-end when done to generate postmortem."
