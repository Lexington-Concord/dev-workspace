#!/usr/bin/env bash
set -euo pipefail

# /plan-to-issues skill
# Convert a plan file to GitHub Issues

SCRIPTS_DIR="$HOME/.claude/scripts"
PLANS_DIR="$HOME/.claude/plans"

# Parse arguments
PLAN_FILE=""
REPO=""
PROJECT=""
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
        --project)
            PROJECT="$2"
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
            echo "Usage: /plan-to-issues [--plan PLAN_FILE] [--project NUMBER] [--repo OWNER/REPO] [--dry-run]"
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

# Find plan file if not specified
if [[ -z "$PLAN_FILE" ]]; then
    # Check for plan marker in environment (set by /start-issue or session)
    if [[ -n "${CLAUDE_PLAN_MARKER:-}" ]]; then
        PLAN_NAME="$CLAUDE_PLAN_MARKER"
        if [[ -f "$PLANS_DIR/$PLAN_NAME/main.md" ]]; then
            PLAN_FILE="$PLANS_DIR/$PLAN_NAME/main.md"
        elif [[ -f "$PLANS_DIR/$PLAN_NAME.md" ]]; then
            PLAN_FILE="$PLANS_DIR/$PLAN_NAME.md"
        fi
    fi

    # Check for recently modified plan (within last 10 minutes)
    if [[ -z "$PLAN_FILE" ]]; then
        RECENT_PLAN=$(find "$PLANS_DIR" -name "main.md" -mmin -10 -type f 2>/dev/null | head -1)
        if [[ -n "$RECENT_PLAN" ]]; then
            PLAN_FILE="$RECENT_PLAN"
        fi
    fi

    if [[ -z "$PLAN_FILE" ]]; then
        echo "ERROR: No plan file specified and no active plan found."
        echo ""
        echo "Usage:"
        echo "  /plan-to-issues --plan ~/.claude/plans/my-plan/main.md"
        echo "  /plan-to-issues --dry-run    # Preview only"
        echo ""
        echo "Tip: Run this immediately after plan mode approval."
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
PYTHON_ARGS=("$SCRIPTS_DIR/plan_to_issues.py" "--plan" "$PLAN_FILE")

if [[ -n "$REPO" ]]; then
    PYTHON_ARGS+=("--repo" "$REPO")
fi

if [[ -n "$PROJECT" ]]; then
    PYTHON_ARGS+=("--project" "$PROJECT")
fi

if [[ "$DRY_RUN" == "true" ]]; then
    PYTHON_ARGS+=("--dry-run")
fi

if [[ "$DEBUG" == "true" ]]; then
    PYTHON_ARGS+=("--debug")
fi

# Run the conversion
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Plan to Issues"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Plan: $PLAN_FILE"
if [[ -n "$PROJECT" ]]; then
    echo "Project: $PROJECT (existing)"
else
    echo "Project: Will create new project"
fi
if [[ "$DRY_RUN" == "true" ]]; then
    echo "Mode: DRY RUN (no issues will be created)"
fi
echo ""

"${PYTHON_ARGS[@]}"
