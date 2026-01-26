#!/usr/bin/env bash
set -euo pipefail

# /debug-publish skill
# Publish debug postmortem to GitHub

SCRIPTS_DIR="$HOME/.claude/scripts"

# Parse arguments
POSTMORTEM=""
PROJECT=""
DEBUG=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --postmortem)
            POSTMORTEM="$2"
            shift 2
            ;;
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
            echo "Usage: /debug-publish [--postmortem PATH] [--project N]"
            exit 1
            ;;
    esac
done

# Check gh CLI is installed and authenticated
if ! command -v gh &> /dev/null; then
    echo "ERROR: gh CLI not found. Install from https://cli.github.com/"
    exit 1
fi

if ! gh auth status &> /dev/null; then
    echo "ERROR: gh CLI not authenticated. Run 'gh auth login' first."
    exit 1
fi

# Build Python command
PYTHON_ARGS=("$SCRIPTS_DIR/debug_session.py" "publish")

if [[ -n "$POSTMORTEM" ]]; then
    PYTHON_ARGS+=("--postmortem" "$POSTMORTEM")
fi

if [[ -n "$PROJECT" ]]; then
    PYTHON_ARGS+=("--project" "$PROJECT")
fi

[[ "$DEBUG" == "true" ]] && echo "Running: ${PYTHON_ARGS[*]}"

# Execute
echo ""
echo "Publishing Debug Postmortem"
echo "==========================="
echo ""

python3 "${PYTHON_ARGS[@]}"

echo ""
echo "Done! Check the GitHub issues above."
