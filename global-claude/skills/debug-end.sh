#!/usr/bin/env bash
set -euo pipefail

# /debug-end skill
# End a debug session and generate postmortem

SCRIPTS_DIR="$HOME/.claude/scripts"

# Parse arguments
SESSION=""
DEBUG=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --session)
            SESSION="$2"
            shift 2
            ;;
        --debug)
            DEBUG=true
            shift
            ;;
        *)
            echo "Unknown option: $1"
            echo "Usage: /debug-end [--session PATH]"
            exit 1
            ;;
    esac
done

# Build Python command for summary first
SUMMARY_ARGS=("$SCRIPTS_DIR/debug_session.py" "summary" "--json")

if [[ -n "$SESSION" ]]; then
    SUMMARY_ARGS+=("--session" "$SESSION")
fi

[[ "$DEBUG" == "true" ]] && echo "Running: ${SUMMARY_ARGS[*]}"

# Get summary for display
SUMMARY=$(python3 "${SUMMARY_ARGS[@]}" 2>/dev/null) || {
    echo "Error: No active debug session found."
    echo ""
    echo "Start a session first with: /debug-start"
    exit 1
}

# Parse summary JSON
SESSION_PATH=$(echo "$SUMMARY" | python3 -c "import sys, json; print(json.load(sys.stdin)['session_path'])")
DURATION=$(echo "$SUMMARY" | python3 -c "import sys, json; print(json.load(sys.stdin).get('duration') or 'Unknown')")
FIXED=$(echo "$SUMMARY" | python3 -c "import sys, json; print(json.load(sys.stdin)['fixed'])")
DEFERRED=$(echo "$SUMMARY" | python3 -c "import sys, json; print(json.load(sys.stdin)['deferred'])")
ESCALATED=$(echo "$SUMMARY" | python3 -c "import sys, json; print(json.load(sys.stdin)['escalated'])")
INVESTIGATING=$(echo "$SUMMARY" | python3 -c "import sys, json; print(json.load(sys.stdin)['investigating'])")
RUNNING_AGENTS=$(echo "$SUMMARY" | python3 -c "import sys, json; print(len(json.load(sys.stdin).get('running_agents', [])))")

# Generate postmortem
POSTMORTEM_ARGS=("$SCRIPTS_DIR/debug_session.py" "postmortem" "--json")

if [[ -n "$SESSION" ]]; then
    POSTMORTEM_ARGS+=("--session" "$SESSION")
fi

[[ "$DEBUG" == "true" ]] && echo "Running: ${POSTMORTEM_ARGS[*]}"

RESULT=$(python3 "${POSTMORTEM_ARGS[@]}")
POSTMORTEM_PATH=$(echo "$RESULT" | python3 -c "import sys, json; print(json.load(sys.stdin)['postmortem_path'])")

# Display output
echo ""
echo "Debug Session Ended"
echo "==================="
echo ""
echo "Session: $SESSION_PATH"
echo "Duration: $DURATION"
echo ""
echo "Summary:"
echo "  Fixed: $FIXED issues"
echo "  Deferred: $DEFERRED issues"
echo "  Escalated: $ESCALATED issues"

if [[ "$INVESTIGATING" -gt 0 ]]; then
    echo "  Still investigating: $INVESTIGATING issues"
fi

if [[ "$RUNNING_AGENTS" -gt 0 ]]; then
    echo ""
    echo "WARNING: $RUNNING_AGENTS agent(s) still running"
    echo "Check on them later with TaskOutput tool."
fi

echo ""
echo "Postmortem: $POSTMORTEM_PATH"
echo ""
echo "Review the postmortem, then run /debug-publish to create GitHub issue."
