#!/usr/bin/env bash
set -euo pipefail

# /plan-sync skill
# Synchronize plan tasks with GitHub Issues

SCRIPTS_DIR="$HOME/.claude/scripts"
PLANS_DIR="$HOME/.claude/plans"

# Parse arguments
PLAN_FILE=""
REPO=""
DRY_RUN=false
DEBUG=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --plan)
            PLAN_FILE="$2"
            shift 2
            ;;
        --repo)
            REPO="$2"
            shift 2
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        --debug)
            DEBUG=true
            shift
            ;;
        *)
            echo "Unknown option: $1"
            echo "Usage: /plan-sync [--plan PLAN_FILE] [--repo OWNER/REPO] [--dry-run] [--debug]"
            exit 1
            ;;
    esac
done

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

# Find active plan file if not specified
if [[ -z "$PLAN_FILE" ]]; then
    # Check for plan marker in conversation (passed via env)
    if [[ -n "${CLAUDE_PLAN_MARKER:-}" ]]; then
        PLAN_NAME="$CLAUDE_PLAN_MARKER"
        if [[ -f "$PLANS_DIR/$PLAN_NAME/main.md" ]]; then
            PLAN_FILE="$PLANS_DIR/$PLAN_NAME/main.md"
        elif [[ -f "$PLANS_DIR/$PLAN_NAME.md" ]]; then
            PLAN_FILE="$PLANS_DIR/$PLAN_NAME.md"
        fi
    fi

    # Fallback to ROADMAP.md in current directory
    if [[ -z "$PLAN_FILE" ]] && [[ -f "ROADMAP.md" ]]; then
        PLAN_FILE="ROADMAP.md"
    fi

    if [[ -z "$PLAN_FILE" ]]; then
        echo "ERROR: No plan file specified and no active plan found."
        echo ""
        echo "Usage:"
        echo "  /plan-sync --plan ~/.claude/plans/my-plan/main.md"
        echo "  /plan-sync --plan ROADMAP.md"
        echo ""
        echo "Or set a plan marker: 📍 Working on: my-plan"
        exit 1
    fi
fi

# Resolve relative paths
if [[ ! "$PLAN_FILE" = /* ]]; then
    PLAN_FILE="$(pwd)/$PLAN_FILE"
fi

# Verify plan file exists
if [[ ! -f "$PLAN_FILE" ]]; then
    echo "ERROR: Plan file not found: $PLAN_FILE"
    exit 1
fi

# Build Python command arguments
PYTHON_ARGS=("$SCRIPTS_DIR/plan_sync.py" "--plan" "$PLAN_FILE")

if [[ -n "$REPO" ]]; then
    PYTHON_ARGS+=("--repo" "$REPO")
fi

if [[ "$DRY_RUN" == "true" ]]; then
    PYTHON_ARGS+=("--dry-run")
fi

if [[ "$DEBUG" == "true" ]]; then
    PYTHON_ARGS+=("--debug")
fi

# Run the sync
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Plan Sync"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Plan: $PLAN_FILE"
if [[ "$DRY_RUN" == "true" ]]; then
    echo "Mode: DRY RUN (no changes will be made)"
fi
echo ""

python3 "${PYTHON_ARGS[@]}"
