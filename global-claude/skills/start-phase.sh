#!/usr/bin/env bash
set -euo pipefail

# /start-phase skill
# Find and start work on a specific phase by plan name

SCRIPTS_DIR="$HOME/.claude/scripts"

# Parse arguments
PLAN_NAME=""
PHASE=""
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
            echo "Usage: /start-phase <plan-name> <phase> [--parallel] [--repo OWNER/REPO]"
            exit 1
            ;;
        *)
            # Positional arguments
            if [[ -z "$PLAN_NAME" ]]; then
                PLAN_NAME="$1"
            elif [[ -z "$PHASE" ]]; then
                PHASE="$1"
            fi
            shift
            ;;
    esac
done

# Validate arguments
if [[ -z "$PLAN_NAME" ]] || [[ -z "$PHASE" ]]; then
    echo "ERROR: Plan name and phase required"
    echo ""
    echo "Usage:"
    echo "  /start-phase user-auth 2           # Start Phase 2 of user-auth plan"
    echo "  /start-phase user-auth \"Phase 2\"   # Same, by full name"
    echo "  /start-phase user-auth 2 --parallel # With parallel execution"
    echo ""
    echo "This command:"
    echo "  - Searches for issue with label 'plan:<plan-name>'"
    echo "  - Matches phase number or title"
    echo "  - Calls /start-issue with found issue"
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

# Determine repo
if [[ -z "$REPO" ]]; then
    REPO=$(git remote get-url origin 2>/dev/null | sed -E 's|.*github\.com[:/]([^/]+/[^/]+)(\.git)?$|\1|' || true)
    if [[ -z "$REPO" ]]; then
        echo "ERROR: Could not determine repo. Specify with --repo."
        exit 1
    fi
fi

# Build plan label
PLAN_LABEL="plan:$PLAN_NAME"

# Search for issues with the plan label
echo "Searching for phases of plan '$PLAN_NAME'..."
echo ""

ISSUES=$(gh issue list --repo "$REPO" --label "$PLAN_LABEL" --state all --json number,title,state --limit 50 2>/dev/null)

if [[ -z "$ISSUES" ]] || [[ "$ISSUES" == "[]" ]]; then
    echo "ERROR: No issues found with label '$PLAN_LABEL'"
    echo ""
    echo "Available plan labels:"
    gh label list --repo "$REPO" --json name --jq '.[] | select(.name | startswith("plan:")) | .name' 2>/dev/null | head -10 || echo "  (none found)"
    exit 1
fi

# Find matching phase
# Phase can be: "2", "Phase 2", "2: Backend Integration", etc.
ISSUE_NUMBER=""

# First try exact phase number match
if [[ "$PHASE" =~ ^[0-9]+$ ]]; then
    # Look for "Phase N:" pattern in title
    ISSUE_NUMBER=$(echo "$ISSUES" | jq -r --arg phase "$PHASE" '.[] | select(.title | test("Phase\\s+" + $phase + "[:\\s]"; "i")) | .number' | head -1)
fi

# If not found, try title search
if [[ -z "$ISSUE_NUMBER" ]]; then
    # Search for phase text in title
    ISSUE_NUMBER=$(echo "$ISSUES" | jq -r --arg phase "$PHASE" '.[] | select(.title | test($phase; "i")) | .number' | head -1)
fi

if [[ -z "$ISSUE_NUMBER" ]]; then
    echo "ERROR: Could not find phase '$PHASE' in plan '$PLAN_NAME'"
    echo ""
    echo "Available phases:"
    echo "$ISSUES" | jq -r '.[] | "  #\(.number) - \(.title) [\(.state)]"'
    exit 1
fi

# Get issue title for display
ISSUE_TITLE=$(echo "$ISSUES" | jq -r --arg num "$ISSUE_NUMBER" '.[] | select(.number == ($num | tonumber)) | .title')
echo "Found: #$ISSUE_NUMBER - $ISSUE_TITLE"
echo ""

# Build start-issue arguments
START_ARGS=("$ISSUE_NUMBER")

if [[ -n "$REPO" ]]; then
    START_ARGS+=("--repo" "$REPO")
fi

if [[ "$PARALLEL" == "true" ]]; then
    START_ARGS+=("--parallel")
fi

if [[ "$DEBUG" == "true" ]]; then
    START_ARGS+=("--debug")
fi

# Call start-issue
exec "$HOME/.claude/skills/start-issue.sh" "${START_ARGS[@]}"
