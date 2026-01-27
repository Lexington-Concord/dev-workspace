#!/usr/bin/env bash
set -euo pipefail

# /orchestrate-phase skill
# Orchestrate automated implementation workflow for a phase

SCRIPTS_DIR="$HOME/.claude/scripts"

# Parse arguments
ISSUE_NUMBER=""
REPO=""
RESUME=false
STATUS=false
PAUSE=false
ABORT=false
DRY_RUN=false
DEBUG=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --repo)
            REPO="$2"
            shift 2
            ;;
        --resume)
            RESUME=true
            shift
            ;;
        --status)
            STATUS=true
            shift
            ;;
        --pause)
            PAUSE=true
            shift
            ;;
        --abort)
            ABORT=true
            shift
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        --debug)
            DEBUG=true
            shift
            ;;
        -*)
            echo "Unknown option: $1"
            echo "Usage: /orchestrate-phase <issue-number> [options]"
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
    echo "  /orchestrate-phase 52              # Start orchestration for issue #52"
    echo "  /orchestrate-phase 52 --resume     # Resume from last checkpoint"
    echo "  /orchestrate-phase 52 --status     # Show current status"
    echo "  /orchestrate-phase 52 --pause      # Pause orchestration"
    echo "  /orchestrate-phase 52 --abort      # Abort and cleanup"
    echo "  /orchestrate-phase 52 --dry-run    # Preview without changes"
    echo ""
    echo "This command orchestrates the full implementation workflow:"
    echo "  1. Pre-validation (prerequisites + project checks)"
    echo "  2. Pre-review (architectural review of phase plan)"
    echo "  3. Implementation (execute phase tasks)"
    echo "  4. Post-review (code review of changes)"
    echo "  5. Fix cycles (address review findings)"
    echo "  6. Results & commit signoff"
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
PYTHON_ARGS=("$SCRIPTS_DIR/orchestrate_phase.py" "$ISSUE_NUMBER")

if [[ -n "$REPO" ]]; then
    PYTHON_ARGS+=("--repo" "$REPO")
fi

if [[ "$RESUME" == "true" ]]; then
    PYTHON_ARGS+=("--resume")
fi

if [[ "$STATUS" == "true" ]]; then
    PYTHON_ARGS+=("--status")
fi

if [[ "$PAUSE" == "true" ]]; then
    PYTHON_ARGS+=("--pause")
fi

if [[ "$ABORT" == "true" ]]; then
    PYTHON_ARGS+=("--abort")
fi

if [[ "$DRY_RUN" == "true" ]]; then
    PYTHON_ARGS+=("--dry-run")
fi

if [[ "$DEBUG" == "true" ]]; then
    PYTHON_ARGS+=("--debug")
fi

# Run the script
python3 "${PYTHON_ARGS[@]}"
