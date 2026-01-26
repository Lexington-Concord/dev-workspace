#!/usr/bin/env bash
set -euo pipefail

# /start-issue skill
# Pull a GitHub Issue to start work

SCRIPTS_DIR="$HOME/.claude/scripts"

# Parse arguments
ISSUE_NUMBER=""
REPO=""
PARALLEL=false
DEBUG=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --repo)
            REPO="$2"
            shift 2
            ;;
        --parallel)
            PARALLEL=true
            shift
            ;;
        --debug)
            DEBUG=true
            shift
            ;;
        -*)
            echo "Unknown option: $1"
            echo "Usage: /start-issue <issue-number> [--parallel] [--repo OWNER/REPO]"
            exit 1
            ;;
        *)
            # Positional argument - issue number
            # Handle #42 or 42 format
            ISSUE_NUMBER="${1#\#}"
            shift
            ;;
    esac
done

# Validate issue number
if [[ -z "$ISSUE_NUMBER" ]]; then
    echo "ERROR: No issue number specified"
    echo ""
    echo "Usage:"
    echo "  /start-issue 42              # Start work on issue #42"
    echo "  /start-issue #42             # Also accepts # prefix"
    echo "  /start-issue 42 --parallel   # Parallel execution mode"
    echo ""
    echo "This command:"
    echo "  - Fetches the issue from GitHub"
    echo "  - Parses the task checklist"
    echo "  - Sets up session context"
    echo "  - With --parallel: Creates worktrees for independent tasks"
    exit 1
fi

# Validate it's a number
if ! [[ "$ISSUE_NUMBER" =~ ^[0-9]+$ ]]; then
    echo "ERROR: Invalid issue number: $ISSUE_NUMBER"
    exit 1
fi

# Check gh CLI is installed
if ! command -v gh &> /dev/null; then
    echo "ERROR: gh CLI not found. Install from https://cli.github.com/"
    exit 1
fi

# Check gh authentication
if ! gh auth status &> /dev/null; then
    echo "ERROR: gh CLI not authenticated. Run 'gh auth login' first."
    exit 1
fi

# Build Python command arguments
PYTHON_ARGS=("$SCRIPTS_DIR/start_issue.py" "$ISSUE_NUMBER")

if [[ -n "$REPO" ]]; then
    PYTHON_ARGS+=("--repo" "$REPO")
fi

if [[ "$PARALLEL" == "true" ]]; then
    PYTHON_ARGS+=("--parallel")
fi

if [[ "$DEBUG" == "true" ]]; then
    PYTHON_ARGS+=("--debug")
fi

# Run the script
python3 "${PYTHON_ARGS[@]}"
