#!/usr/bin/env bash
set -euo pipefail

# /decompose-plan skill
# Decompose plan into hierarchical sub-plans by:
# 1. Detecting "## Phase N:" sections
# 2. Creating sub-plan files in appropriate categories
# 3. Updating main.md frontmatter with sub_plans array
# 4. Optionally syncing to Notion

SCRIPTS_DIR="$HOME/.claude/scripts"
PLANS_DIR="$HOME/.claude/plans"

# Parse arguments
PLAN_FILE=""
DRY_RUN=false
FORCE=false
CATEGORY=""
SYNC_NOTION=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --plan)
            PLAN_FILE="$2"
            shift 2
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        --force)
            FORCE=true
            shift
            ;;
        --category)
            CATEGORY="$2"
            shift 2
            ;;
        --sync)
            SYNC_NOTION=true
            shift
            ;;
        *)
            echo "Unknown option: $1"
            echo "Usage: /decompose-plan [--plan PLAN_FILE] [--dry-run] [--force] [--category CATEGORY] [--sync]"
            exit 1
            ;;
    esac
done

# Find active plan file if not specified
if [[ -z "$PLAN_FILE" ]]; then
    echo "Looking for active plan file..."

    # Method 1: Check for plan marker in current todos
    TODOS_DIR="$HOME/.claude/todos"
    if [[ -d "$TODOS_DIR" ]]; then
        LATEST_TODO=$(ls -t "$TODOS_DIR"/*.json 2>/dev/null | head -1)
        if [[ -n "$LATEST_TODO" ]]; then
            # Look for plan marker
            PLAN_MARKER=$(jq -r '.todos[]? | select(.content | test("📍 Working on:|Active plan:|Plan:"; "i")) | .content' "$LATEST_TODO" 2>/dev/null | head -1 || echo "")

            if [[ -n "$PLAN_MARKER" ]]; then
                # Extract plan name
                PLAN_NAME=$(echo "$PLAN_MARKER" | sed -E 's/.*📍 *Working on: *//i' | sed -E 's/.*Active plan: *//i' | sed -E 's/.*Plan: *//i' | xargs)

                if [[ -n "$PLAN_NAME" ]]; then
                    echo "✓ Found plan marker: $PLAN_NAME"

                    # Try to find the plan file
                    if [[ -f "$PLANS_DIR/$PLAN_NAME/main.md" ]]; then
                        PLAN_FILE="$PLANS_DIR/$PLAN_NAME/main.md"
                    elif [[ -f "$PLANS_DIR/$PLAN_NAME.md" ]]; then
                        PLAN_FILE="$PLANS_DIR/$PLAN_NAME.md"
                    else
                        PLAN_FILE=$(find "$PLANS_DIR" -path "*/$PLAN_NAME/main.md" -o -path "*/$PLAN_NAME.md" 2>/dev/null | head -1 || echo "")
                    fi
                fi
            fi
        fi
    fi

    # Method 2: Fall back to recently modified plan file
    if [[ -z "$PLAN_FILE" ]]; then
        echo "⚠️  No plan marker found, falling back to recently modified plan..."
        PLAN_FILE=$(find "$PLANS_DIR" -name "main.md" -type f -mmin -120 -print0 | \
            xargs -0 ls -t 2>/dev/null | head -1 || echo "")
    fi

    if [[ -z "$PLAN_FILE" ]]; then
        echo "❌ No active plan file found"
        echo "   Add a todo marker like: 📍 Working on: plan-name"
        echo "   Or specify plan with: /decompose-plan --plan path/to/main.md"
        exit 1
    fi

    echo "✓ Using plan: $(basename "$(dirname "$PLAN_FILE")")/$(basename "$PLAN_FILE")"
fi

# Expand tilde in plan path
PLAN_FILE="${PLAN_FILE/#\~/$HOME}"

# Verify plan file exists
if [[ ! -f "$PLAN_FILE" ]]; then
    echo "❌ Plan file not found: $PLAN_FILE"
    exit 1
fi

# Build command arguments
ARGS=("$PLAN_FILE")

if [[ "$DRY_RUN" == "true" ]]; then
    ARGS+=("--dry-run")
fi

if [[ "$FORCE" == "true" ]]; then
    ARGS+=("--force")
fi

if [[ -n "$CATEGORY" ]]; then
    ARGS+=("--category" "$CATEGORY")
fi

if [[ "$SYNC_NOTION" == "true" ]]; then
    ARGS+=("--sync")
fi

# Run decomposition
python3 "$SCRIPTS_DIR/decompose_plan.py" "${ARGS[@]}"

if [[ $? -ne 0 ]]; then
    echo "❌ Decomposition failed"
    exit 1
fi

echo ""
echo "💡 Tip: Run /session-done to capture this decomposition in your handoff"
